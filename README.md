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

## Cost

Prices checked 2026-12-08 at https://console.groq.com/docs/models: $0.33 per 1M input tokens and $0.71 per 1M output tokens.

Formula: `cost = prompt_tokens/1M * input_price + completion_tokens/1M * output_price`.

Tagging: 18,524 prompt + 9,839 completion tokens over 200 messages and 20 successful calls.

```text
200-message tagging = (18,524/1M*$0.33) + (9,839/1M*$0.71) = $0.01309861
tagging-only per 1,000 = $0.01309861 * 5 = $0.06549305
```

Drafting: 3,385 prompt + 1,991 completion tokens over 10 successful calls.

```text
10 drafts = (3,385/1M*$0.33) + (1,991/1M*$0.71) = $0.00253066
tagging + one draft per message per 1,000
= $0.06549305 + ($0.00253066/10 * 1,000)
= $0.31855905
```

Failed 429 calls are not included. GPT-OSS reasoning tokens count as completion tokens. The earlier 22 draft responses from older prompts are excluded.

## What broke / what I couldn't do

- Sandbox network calls first failed with a network/proxy `APIConnectionError`.
- `llama-3.3-70b-versatile` returned HTTP 404 for this key.
- GPT-OSS JSON mode returned HTTP 400 until the word “json” was added to the messages.
- The 8,000 TPM free/developer-tier limit caused 42 failed HTTP 429 calls in the final live log: 16 tagging and 26 drafting. The workflow now uses batches of 10 and server-guided backoff.
- A backoff `UnboundLocalError` occurred when the exception variable was used outside its `except` scope; it was fixed.
- The draft prompt was tightened more than once, but raw drafts still violated policy with invented timelines/features/requests, an immediate check/unlock promise, placement claims, and Devanagari in a Roman-script reply.
- I hand-corrected the final ten `draft_reply` values; raw drafts remain in `output_llm_drafts_raw.csv`.

True limits: only a sample of tags was manually checked by me; no purchase date or watch-percentage data exists, so refund replies only state policy and ask for details; employer labels may differ on the “amount deducted, access nahi mila” and “paisa kat gaya but course nahi khula” template (about 10 messages, tagged `payment_failed` rather than `course_access`).


## Reproducibility

Using the current `workflow.py` with `--tag-only --model openai/gpt-oss-120b`, the second tagging run produced 200/200 identical intents versus `output.csv`. There were no differing rows. The rerun made 20 successful tagging calls and recorded 15 failed HTTP 429 attempts; rerun tokens were 19,844 prompt and 11,093 completion. The rerun was written to `output_rerun.csv` and did not overwrite the final output files.
