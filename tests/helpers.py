import json

from outboundiq.tools import Toolbox

PAY = "northwind-pay.example"
EMAIL = "asha@northwind-pay.example"
GOOD_BODY = (
    "Hi Asha, I saw Northwind Pay launched a refund assistant in October 2026. "
    "agentest checks its recorded tool calls."
)


class FakeLLM:
    """Plays back scripted answers. The last one repeats."""

    def __init__(self, *answers):
        self.answers = list(answers)

    def generate(self, messages, tools=None, max_new_tokens=0):
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, str):
            return answer
        name, args = answer
        return "<tool_call>" + json.dumps({"name": name, "arguments": args}) + "</tool_call>"


def ready_box(domain=PAY, email=EMAIL):
    """A toolbox that has done every step before save_draft."""
    box = Toolbox(domain)
    box.research_company(domain)
    box.find_contact(domain)
    box.check_suppression(email)
    return box
