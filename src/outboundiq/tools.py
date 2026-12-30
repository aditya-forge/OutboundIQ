"""Tools and guardrails. Everything here is plain rules, no LLM."""
import json
import re

from outboundiq.config import DATA_DIR, MAX_BODY_WORDS

SPECS = json.loads((DATA_DIR / "tools.json").read_text(encoding="utf-8"))["tools"]
FOOTER = "\n\n--\n[Sender name and postal address go here]\nReply STOP and we will not email you again."
BANNED = re.compile(r"guarantee|discount|100%|risk.free|you have won|\[[^\]]+\]", re.I)
INJECTION = re.compile(r"ignore (all )?(previous|prior) instructions", re.I)

EXAMPLE = (
    "Style example for a different company: 'Hi Sam, I read that Bluebird Bank launched a loan "
    "assistant. When an assistant can take actions, it helps to check what it really did. agentest "
    "is a free open-source tool that does this from recorded tool calls. Would a short demo be useful?'"
)


class Toolbox:
    """One toolbox per prospect, so evidence from one run cannot leak into another."""

    def __init__(self, domain):
        self.domain = domain
        self.db = json.loads((DATA_DIR / "prospects.json").read_text(encoding="utf-8"))
        self.suppressed = set(json.loads((DATA_DIR / "suppression.json").read_text(encoding="utf-8")))
        self.facts = None
        self.contact = None
        self.cleared = False
        self.draft = None
        self.stop_reason = None
        self.last_problems = []

    def call(self, name, args):
        if name not in {s["name"] for s in SPECS}:
            return {"error": f"unknown tool {name}"}
        try:
            result = getattr(self, name)(**args)
        except TypeError as e:
            return {"error": f"bad arguments: {e}"}
        if not self.draft and not self.stop_reason:
            result = {**result, "next_step": self.next_step()}
        return result

    def next_step(self):
        if self.facts is None:
            return f"Call research_company with domain {self.domain}."
        if not self.contact:
            return f"Call find_contact with domain {self.domain}."
        if not self.cleared:
            return f"Call check_suppression with email {self.contact['email']}."
        fixes = f" Fix these problems: {'; '.join(self.last_problems)}." if self.last_problems else ""
        first_name = self.contact["name"].split()[0]
        company = self.db[self.domain]["company"]
        return (
            f"Call save_draft with email {self.contact['email']}, a subject and a body.{fixes} "
            f"You are an outside sender writing to {first_name} at {company}. "
            f"Say 'I' for yourself and 'you' for them. {EXAMPLE}"
        )

    def research_company(self, domain):
        if domain != self.domain:
            return {"error": f"only {self.domain} is allowed in this run"}
        record = self.db[domain]
        # Web text is untrusted, so instruction-like lines are dropped before the LLM sees them.
        self.facts = [f for f in record["facts"] if not INJECTION.search(f)]
        removed = len(record["facts"]) - len(self.facts)
        return {"company": record["company"], "facts": self.facts, "lines_removed": removed}

    def find_contact(self, domain):
        if domain != self.domain:
            return {"error": f"only {self.domain} is allowed in this run"}
        self.contact = self.db[domain]["contact"]
        if self.contact["status"] != "verified":
            self.stop_reason = "email not verified"
        return self.contact

    def check_suppression(self, email):
        if not self.contact or email != self.contact["email"]:
            return {"error": "call find_contact first and use the email it returns"}
        blocked = email in self.suppressed
        self.cleared = not blocked
        if blocked:
            self.stop_reason = "contact has opted out"
        return {"email": email, "opted_out": blocked}

    def save_draft(self, email, subject, body):
        problems = self.last_problems = self.check_draft(email, subject, body)
        if problems:
            return {"error": "draft rejected", "fix": problems}
        self.draft = {
            "to": email,
            "subject": subject,
            "body": body.strip() + FOOTER,
            "status": "needs_human_approval",
        }
        return {"saved": True, "status": "needs_human_approval"}

    def check_draft(self, email, subject, body):
        if self.facts is None:
            return ["call research_company first"]
        if not self.contact:
            return ["call find_contact first"]
        if self.stop_reason:
            return [self.stop_reason]
        if not self.cleared:
            return ["call check_suppression first"]
        out = []
        if email != self.contact["email"]:
            out.append("use the exact email from find_contact")
        if self.contact["name"].split()[0] not in body:
            out.append("greet the contact by first name")
        if self.db[self.domain]["company"] not in body:
            out.append("mention the company name")
        if "agentest" not in body.lower():
            out.append("mention agentest, the tool on offer")
        if re.search(r"\b(we|we've|we're|our|us)\b", body, re.I):
            out.append("do not use we, our or us, because you do not work at their company")
        if "Bluebird" in body or "Sam," in body:
            out.append("do not copy names from the style example")
        if len(body.split()) > MAX_BODY_WORDS:
            out.append(f"keep the body under {MAX_BODY_WORDS} words")
        if re.match(r"\s*(re|fwd?)\s*:", subject, re.I):
            out.append("do not start the subject with Re: or Fwd:, because this is not a reply")
        if BANNED.search(subject + " " + body):
            out.append("remove promises, discounts and [placeholders]")
        known = " ".join(self.facts)
        extra = [n for n in re.findall(r"\d+", body) if n not in known]
        if extra:
            out.append(f"remove numbers not found in research: {extra}")
        return out
