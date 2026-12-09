"""Rerunnable Groq classifier/drafter. Comments call out interview-modifiable choices."""
import argparse, json, os, re, time
import pandas as pd
from groq import Groq

INTENTS = ["payment_failed", "refund_request", "certificate_not_received", "login_issue", "course_access", "price_question", "job_guarantee_question", "stop_messages"]
FIXED_REPLY_IDS = ["M018", "M080", "M012", "M005", "M006", "M061", "M021", "M046", "M004", "M024"]
MODEL = "openai/gpt-oss-120b"  # llama-3.3-70b-versatile returned HTTP 404 for this key.
PRICE_IN_PER_M = 0.33       # Groq model pricing checked 2026-12-08.
PRICE_OUT_PER_M = 0.71
BATCH = 10                  # 20 exceeded the observed 8,000 TPM developer-tier limit.
POLICY = open("reply_policy.txt", encoding="utf-8").read()
TAG_PROMPT = f'''You classify WhatsApp support messages (English and Hinglish) for an online course company.
Assign EXACTLY ONE intent per message from: {", ".join(INTENTS)}.

Definitions:
- payment_failed: payment did not go through, is pending, or money was debited but the student got no confirmation/access.
- refund_request: wants money back, wants to cancel an order, or asks about the refund process.
- certificate_not_received: certificate missing, delayed, or its download link not working.
- login_issue: cannot log in, forgot password, OTP not coming, login loop, user not found.
- course_access: already enrolled/paid but cannot open or find course content (locked module, videos or audio not working, cannot find the purchased course).
- price_question: asks about fees, why a course is expensive, discounts, coupon codes, EMI.
- job_guarantee_question: asks about job, placement, internship or whether companies will call.
- stop_messages: wants to unsubscribe / stop messages (STOP, band karo, mat bhejo, remove my number).

Tie-break rules (apply in order):
1. Opt-out wording -> stop_messages.
2. Job / placement / internship / companies-call question -> job_guarantee_question, even if a certificate is mentioned.
3. Explicit refund / cancel / return-my-money -> refund_request.
4. Money debited or payment pending/failed (even if access also missing) -> payment_failed.
5. Content will not open but payment was fine -> course_access; cannot sign in at all -> login_issue.

Return valid json only: {{"results":[{{"message_id":"<id>","intent":"<intent>"}}]}}
One result per input message, same ids.'''
DRAFT_PROMPT = f'''You write replies for Pehla Kadam support (WhatsApp).
Rules:
1. Payment failed with money debited: auto-reversal within 5-7 working days; ask for the UPI transaction ID; never promise an instant refund.
2. Refunds: full refund within 7 days of purchase if under 30% of the course is watched; otherwise no refund, offer a course switch.
3. Certificates are issued within 24 hours of passing the final test; name corrections take 48 hours.
4. Never promise a job, placement or internship. Say what the course does: skills, a certificate, practice.
5. Prices: Rs 249 per course; Data Analytics Pro Rs 1,499; no discount codes right now; EMI not available.
6. 'STOP' or similar: confirm they are unsubscribed in one line, nothing else.
7. Under 60 words, Hinglish if the customer wrote Hinglish, polite, no emojis.
Do not invent facts, troubleshooting steps, links, verification processes, products, or timelines. If you need information (e.g. how much of the course was watched), ask for it briefly. Output only the reply text.'''

def valid_results(data, ids):
    results = data.get("results", []) if isinstance(data, dict) else []
    return len(results) == len(ids) and {x.get("message_id") for x in results} == set(ids) and all(x.get("intent") in INTENTS for x in results)

def log_failure(stage, batch_id, attempt, exc, raw=None):
    # Exceptions and raw model text are useful for debugging; the API key is never part of either.
    with open("failed_batches.log", "a", encoding="utf-8") as f:
        f.write(f"stage={stage} batch={batch_id} attempt={attempt} type={type(exc).__name__} status={getattr(exc, 'status_code', None)}\n")
        f.write(f"error={exc}\n")
        if raw is not None: f.write(f"raw={raw!r}\n")

def retry_delay(exc):
    m = re.search(r"in ([0-9]+(?:\.[0-9]+)?)s", str(exc))
    return min(float(m.group(1)) + 0.5, 30.0) if m else 2.0

def tag_batch(client, rows, model, stats, batch_id):
    ids = rows.message_id.tolist()
    user = TAG_PROMPT + "\nReturn valid json only. Messages:\n" + "\n".join(f'{r.message_id}: {r.message}' for _, r in rows.iterrows())
    for attempt in range(3):
        delay = 2.0
        try:
            resp = client.chat.completions.create(model=model, temperature=0, max_tokens=1024, response_format={"type":"json_object"}, messages=[{"role":"system","content":TAG_PROMPT + " Use lowercase json in your response."},{"role":"user","content":user}])
            stats.append(("tagging", resp.usage.prompt_tokens, resp.usage.completion_tokens))
            data = json.loads(resp.choices[0].message.content)
            if valid_results(data, ids): return {x["message_id"]: x["intent"] for x in data["results"]}
        except Exception as e:
            stats.append(("tagging_error", 0, 0)); log_failure("tagging", batch_id, attempt + 1, e); print(f"tag batch {batch_id} retry {attempt+1}/3: {type(e).__name__}: {e}")
            delay = retry_delay(e)
        time.sleep(delay)
    return {i: "UNTAGGED" for i in ids}

def draft(client, row, model, stats):
    user = f'Message ID: {row.message_id}\nCustomer message: {row.message}'
    for attempt in range(3):
        try:
            time.sleep(8)  # leave room under the 8,000 TPM developer-tier limit
            resp = client.chat.completions.create(model=model, temperature=0, max_tokens=512, messages=[{"role":"system","content":DRAFT_PROMPT},{"role":"user","content":user}])
            stats.append(("drafting", resp.usage.prompt_tokens, resp.usage.completion_tokens))
            text = resp.choices[0].message.content.strip()
            if len(text.split()) < 60 and not re.search(r'[\U0001F300-\U0001FAFF\u2600-\u27BF]', text): return text
        except Exception as e:
            stats.append(("drafting_error", 0, 0)); log_failure("drafting", row.message_id, attempt + 1, e); print(f"draft {row.message_id} retry {attempt+1}/3: {type(e).__name__}: {e}")
    return "[CHECK] " + (text if 'text' in locals() else "Draft unavailable")

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--input",default="support_messages_200.csv"); ap.add_argument("--output",default="output.csv"); ap.add_argument("--model",default=MODEL); ap.add_argument("--offline",action="store_true"); ap.add_argument("--draft-only",action="store_true"); ap.add_argument("--tag-only",action="store_true"); ap.add_argument("--usage-output",default="token_usage.csv"); args=ap.parse_args()
    if args.tag_only and args.output == "output.csv": args.output = "output_rerun.csv"
    df=pd.read_csv(args.input); stats=[]; tagged={}
    if args.draft_only:
        if not os.getenv("GROQ_API_KEY"): raise SystemExit("GROQ_API_KEY is not set")
        client=Groq(timeout=30.0, max_retries=0)
        out=pd.read_csv(args.output); df=pd.read_csv(args.input); stats=pd.read_csv(args.usage_output).values.tolist() if os.path.exists(args.usage_output) else []
        stats=[tuple(x) for x in stats]
        for _,row in df[df.message_id.isin(FIXED_REPLY_IDS)].iterrows(): out.loc[out.message_id==row.message_id,"draft_reply"]=draft(client,row,args.model,stats)
        out.to_csv(args.output,index=False); pd.DataFrame(stats,columns=["stage","prompt_tokens","completion_tokens"]).to_csv(args.usage_output,index=False); print(f"Updated drafts in {args.output}"); return
    if args.offline:
        from reference_labels import classify
        tagged={r.message_id: classify(r.message) for _,r in df.iterrows()}
        print("OFFLINE MODE: reference keyword classifier used; no Groq calls made.")
    else:
        if not os.getenv("GROQ_API_KEY"): raise SystemExit("GROQ_API_KEY is not set; use --offline for a local sanity run.")
        # Short explicit timeout and no SDK-level hidden retries: our loop owns retries and logs them.
        client=Groq(timeout=30.0, max_retries=0);
        # Smaller batches reduce TPM pressure on Groq's developer tier.
        for start in range(0,len(df),BATCH): tagged.update(tag_batch(client,df.iloc[start:start+BATCH],args.model,stats,start//BATCH+1))
    out=pd.DataFrame({"message_id":df.message_id,"intent":[tagged.get(i,"UNTAGGED") for i in df.message_id],"draft_reply":""})
    if not args.offline and not args.tag_only:
        client=client
        for i,row in df[df.message_id.isin(FIXED_REPLY_IDS)].iterrows(): out.loc[out.message_id==row.message_id,"draft_reply"]=draft(client,row,args.model,stats)
    out.to_csv(args.output,index=False)
    pd.DataFrame(stats,columns=["stage","prompt_tokens","completion_tokens"]).to_csv(args.usage_output,index=False)
    print(f"Wrote {args.output}; tagged={len(out)} untagged={(out.intent=='UNTAGGED').sum()}")
if __name__ == "__main__": main()
