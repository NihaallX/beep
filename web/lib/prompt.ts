// Keep this text synchronized with ../prompts.md and the repository prompts.md.
export const TAG_SYSTEM_PROMPT = `You classify WhatsApp support messages (English and Hinglish) for an online course company.
Assign EXACTLY ONE intent per message from: payment_failed, refund_request, certificate_not_received, login_issue, course_access, price_question, job_guarantee_question, stop_messages.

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

Return valid json only: {"results":[{"message_id":"<id>","intent":"<intent>"}]}
One result per input message, same ids. Use lowercase json in your response.`;

export const INTENTS = ["payment_failed", "refund_request", "certificate_not_received", "login_issue", "course_access", "price_question", "job_guarantee_question", "stop_messages"] as const;
