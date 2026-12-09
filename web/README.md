# Beep support-inbox demo

This is a small Next.js App Router demo. It reads static JSON copied from the completed take-home artifacts at build time; it never calls Groq during a build and it does not rerun the 200-message workflow. The full rerun remains the repository command `python workflow.py --model openai/gpt-oss-120b`. The page shows the LLM tags, raw drafts, hand-corrected drafts, measured cost, and limitations. The live demo only tags one message; it deliberately does not draft replies.

## Local run

```powershell
cd D:\beep\web
npm install
$env:GROQ_API_KEY = "your-key"
npm run dev
```

Open `http://localhost:3000`. The key is read server-side from `process.env.GROQ_API_KEY`; never put it in client code or commit `.env.local`. For local convenience, create `web/.env.local` yourself with `GROQ_API_KEY=...`; it is gitignored.

## Deploy to Vercel

1. Push the repository to GitHub.
2. In Vercel, import the repository and set the project root to `web`.
3. Add `GROQ_API_KEY` in the Vercel project Environment Variables.
4. Deploy.

The API route uses `openai/gpt-oss-120b`, temperature 0, JSON mode, and a 10-second timeout/max duration. It has a best-effort in-memory limit of 5 requests per IP per 10 minutes and 200 requests per cold-start process per day. These counters reset on cold starts and are not a durable abuse-prevention system.

Vercel documentation checked 2026-12-09: without Fluid Compute, Hobby functions default to 10 seconds and can be configured up to 60 seconds; Fluid Compute documents Hobby up to 300 seconds. This demo sets 10 seconds: https://vercel.com/docs/functions/limitations

## Data provenance

`data/` is build-time JSON copied from `output.csv`, `reference_labels.csv`, `support_messages_200.csv`, `output_llm_drafts_raw.csv`, `token_usage_draft_run.csv`, and the measured README cost figures. The agreement shown is against my own keyword-rule check, not Beep's ground truth labels. The final ten drafts were hand-corrected because raw LLM drafts violated policy.
