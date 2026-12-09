import { NextRequest, NextResponse } from "next/server";
import Groq from "groq-sdk";
import { INTENTS, TAG_SYSTEM_PROMPT } from "../../../lib/prompt";

export const runtime = "nodejs";
export const maxDuration = 10;

type Window = { count: number; resetAt: number };
const ipWindows = new Map<string, Window>();
let daily = { count: 0, resetAt: Date.now() + 24 * 60 * 60 * 1000 };
const PRICE_IN_PER_M = 0.33;
const PRICE_OUT_PER_M = 0.71;

function limit(ip: string) {
  const now = Date.now();
  if (now >= daily.resetAt) daily = { count: 0, resetAt: now + 24 * 60 * 60 * 1000 };
  const current = ipWindows.get(ip);
  if (!current || now >= current.resetAt) ipWindows.set(ip, { count: 0, resetAt: now + 10 * 60 * 1000 });
  const window = ipWindows.get(ip)!;
  if (window.count >= 5) return "Too many requests from this IP. Please try again in a few minutes.";
  if (daily.count >= 200) return "The demo's daily limit has been reached. Please try again tomorrow.";
  window.count += 1; daily.count += 1;
  return null;
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const message = typeof body?.message === "string" ? body.message.trim() : "";
    if (!message || message.length > 300) return NextResponse.json({ error: "Enter a message between 1 and 300 characters." }, { status: 400 });
    const blocked = limit(request.headers.get("x-forwarded-for")?.split(",")[0]?.trim() || "unknown");
    if (blocked) return NextResponse.json({ error: blocked }, { status: 429 });
    if (!process.env.GROQ_API_KEY) return NextResponse.json({ error: "The demo is not configured with a Groq key." }, { status: 503 });
    const client = new Groq({ apiKey: process.env.GROQ_API_KEY, timeout: 8000, maxRetries: 0 });
    const completion = await client.chat.completions.create({
      model: "openai/gpt-oss-120b", temperature: 0, max_tokens: 256,
      response_format: { type: "json_object" },
      messages: [{ role: "system", content: TAG_SYSTEM_PROMPT }, { role: "user", content: `Return valid json for this one message:\nmessage_id: demo\nmessage: ${message}` }]
    });
    const content = completion.choices[0]?.message?.content || "";
    const parsed = JSON.parse(content);
    const intent = parsed?.results?.[0]?.intent;
    if (!INTENTS.includes(intent)) return NextResponse.json({ error: "Groq returned an invalid intent; no default was applied." }, { status: 502 });
    const prompt = completion.usage?.prompt_tokens ?? 0;
    const output = completion.usage?.completion_tokens ?? 0;
    return NextResponse.json({ intent, tokens: { prompt, completion: output }, costUsd: prompt / 1_000_000 * PRICE_IN_PER_M + output / 1_000_000 * PRICE_OUT_PER_M });
  } catch (error: unknown) {
    const status = (error as { status?: number }).status;
    const safe = error as { name?: string; message?: string };
    console.error("Groq tag request failed", { type: safe.name || "Error", status: status || null, message: safe.message || "unknown" });
    const message = status === 429 ? "Groq free-tier limit reached, try again in a minute" : "The tagger could not complete this request. Please try again.";
    return NextResponse.json({ error: message }, { status: status === 429 ? 429 : 502 });
  }
}
