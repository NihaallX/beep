# Pehla Kadam support workflow

## Current state

The live workflow used Groq `openai/gpt-oss-120b`, temperature 0, JSON mode for tagging, 10-message batches, three application-level attempts, and a 30-second client timeout. `output.csv` contains 200 LLM-tagged intents and exactly 10 hand-corrected replies. Raw LLM drafts are preserved in `output_llm_drafts_raw.csv`.

How to run: `support_messages_200.csv` and `reply_policy.txt` must sit next to `workflow.py`.

Run:

```powershell
$line = Get-Content .env | Where-Object { $_ -match '^GROQ_API_KEY=' } | Select-Object -First 1
$env:GROQ_API_KEY = $line.Substring('GROQ_API_KEY='.Length)
python workflow.py --model openai/gpt-oss-120b
python check.py
```

`--offline` is only a keyword-classifier sanity mode, not the submitted workflow.

## Verification

`check.py` agreement: 100.00% (200/200) against `reference_labels.csv`. This is against a keyword-rule check written by me, NOT ground truth or the employer's labels. No disagreements were printed. The final output has 200 rows, 0 `UNTAGGED` rows, and 10 non-empty draft cells.

Each final draft is under 60 words, has no emoji, and has no Devanagari characters. I hand-corrected all ten after reviewing raw LLM violations: invented timelines including “57 working days” and unsupported refund-arrival timing; invented features such as live projects and comprehensive content; unsupported troubleshooting, order-ID, registered-number, and payment-detail requests; a promise to check/unlock immediately; unsupported placement/networking claims; and Devanagari in a Roman-script reply.

Manually reviewed: __ of 200, disagreed with __

## Cost per 1,000 messages

> Tagging only: about $0.065. Tagging plus an LLM-drafted reply for every message: about $0.32. Worked out from measured tokens on `openai/gpt-oss-120b`: tagging used 18,524 input and 9,839 output tokens for 200 messages; drafting used 3,385 input and 1,991 output tokens for 10 replies. At $0.33 / $0.71 per million input / output tokens (Groq pricing page, checked 8 Dec 2026), that's $0.0131 per 200 tags and $0.000253 per draft. Failed 429 calls and earlier draft attempts are not counted, and reasoning tokens are included in output tokens. In practice only a fraction of messages need a drafted reply, so the real cost is closer to the tagging-only figure.

## What broke / limits

- The first Groq calls failed because of a sandbox network block.
- `llama-3.3-70b-versatile` returned 404 for my key, so I switched to `gpt-oss-120b`.
- JSON mode returned 400 until the prompt contained the word "json".
- The free tier's 8,000 tokens-per-minute limit caused 42 failed 429 calls. I cut the batch size to 10 and added server-delay backoff, which also exposed an UnboundLocalError in my own retry code.
- The model's draft replies repeatedly broke the policy: invented timelines ("57 working days"), invented features, promises to check immediately, and Devanagari in a Roman-script reply. I tightened the draft prompt several times and it still wasn't clean, so I threw the LLM drafts away and wrote the final 10 by hand. The raw drafts are in the repo.
- I did not have Beep's labels. I compared against a keyword-rule check I wrote myself, so the 200/200 agreement only shows the LLM agrees with my reading. The least certain labels are "amount deducted, access nahi mila" / "paisa kat gaya but course nahi khula" (payment_failed vs course_access), and "where do I find my purchased course".
- Refund replies can only state the policy and ask for details, because there's no purchase date or watch-percentage data.


## Reproducibility

Using the current `workflow.py` with `--tag-only --model openai/gpt-oss-120b`, the second tagging run produced 200/200 identical intents versus `output.csv`. There were no differing rows. The rerun made 20 successful tagging calls and recorded 15 failed HTTP 429 attempts; rerun tokens were 19,844 prompt and 11,093 completion. The rerun was written to `output_rerun.csv` and did not overwrite the final output files.
