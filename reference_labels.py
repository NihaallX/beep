"""Independent keyword sanity check; this is not the submitted workflow."""
import re
import pandas as pd

INTENTS = ["payment_failed", "refund_request", "certificate_not_received", "login_issue", "course_access", "price_question", "job_guarantee_question", "stop_messages"]

def classify(message: str) -> str:
    s = message.lower()
    rules = [
        ("stop_messages", r"\bstop\b|unsubscribe|mat bhejo|remove my number|band karo|stop sending"),
        ("job_guarantee_question", r"job|placement|internship|companies call|naukri"),
        ("refund_request", r"refund|cancel order|return my money|refund process"),
        ("payment_failed", r"money debited|amount gone|paisa kat|payment pending|payment failed|deducted|debit"),
        ("certificate_not_received", r"certificate|certificat|download link"),
        ("login_issue", r"otp|forgot password|login|sign in|user not found|login loop"),
        ("course_access", r"course.*(open|access|open nahi|khul nahi)|access.*course|purchased course|where do i find.*course|locked|module|video|audio|content"),
        ("price_question", r"price|cost|discount|coupon|emi|expensive|mehenga|student discount|kitne ka|kitna"),
    ]
    for intent, pattern in rules:
        if re.search(pattern, s):
            return intent
    return "UNTAGGED"

def build(input_csv="support_messages_200.csv", output_csv="reference_labels.csv"):
    df = pd.read_csv(input_csv)
    out = df[["message_id", "message"]].copy()
    out["intent"] = out.message.map(classify)
    out[["message_id", "intent"]].to_csv(output_csv, index=False)
    return out

if __name__ == "__main__":
    build()
