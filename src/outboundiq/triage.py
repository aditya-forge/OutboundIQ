"""Sort replies to outreach emails."""
import re

OPT_OUT = re.compile(
    r"\b(unsubscribe|remove me|take me off|opt.?out"
    r"|(stop|quit|don.?t|do not) (e-?mail|contact|messag|writ)\w*)\b"
    r"|^\s*stop\W*$",
    re.I,
)
OUT_OF_OFFICE = re.compile(r"out of (the )?office|automatic reply|auto.?reply|annual leave", re.I)

ROUTES = {
    "positive": "human salesperson",
    "objection": "human salesperson",
    "out_of_office": "try again after return date",
    "unsubscribe": "add to suppression list",
    "unclear": "human review",
}
PROMPT = (
    "Classify the reply to a sales email. Answer with one word: positive or objection. "
    "positive = wants a call or more information. "
    "objection = has a doubt, a competitor, or no budget."
)


def triage(llm, text):
    """Return (label, decided_by). Rules handle opt-outs, so a model mistake cannot miss them."""
    if OPT_OUT.search(text):
        return "unsubscribe", "rule"
    if OUT_OF_OFFICE.search(text):
        return "out_of_office", "rule"
    messages = [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]
    answer = llm.generate(messages, max_new_tokens=5).lower()
    label = next((k for k in ("positive", "objection") if k in answer), "unclear")
    return label, "llm"
