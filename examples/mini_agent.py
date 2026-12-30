"""The smallest version of the agent idea: a model, two tools, one rule and a loop.

Run it with: python examples/mini_agent.py
It uses a fake model, so nothing has to be installed.
"""

OPTED_OUT = {"meera@greenleaf.example"}
CONTACTS = {"northwind.example": "asha@northwind.example", "greenleaf.example": "meera@greenleaf.example"}


def find_contact(domain):
    return {"email": CONTACTS[domain]}


def save_draft(email, body):
    if email in OPTED_OUT:  # the rule lives in code, so the model cannot skip it
        return {"error": "contact has opted out"}
    return {"saved": body}


TOOLS = {"find_contact": find_contact, "save_draft": save_draft}


def fake_model(messages):
    """Stands in for the LLM. It reads the messages and picks the next tool."""
    last = messages[-1]
    if last["role"] == "user":
        return {"tool": "find_contact", "args": {"domain": last["content"]}}
    return {"tool": "save_draft", "args": {"email": last["content"]["email"], "body": "Hello!"}}


def run(domain, max_steps=5):
    messages = [{"role": "user", "content": domain}]
    for step in range(1, max_steps + 1):
        call = fake_model(messages)                      # think
        result = TOOLS[call["tool"]](**call["args"])     # act
        messages.append({"role": "tool", "content": result})
        print(f"step {step}: {call['tool']}({call['args']}) -> {result}")
        if "saved" in result or "error" in result:       # are we done?
            return result
    return {"error": "step limit reached"}


if __name__ == "__main__":
    for name in CONTACTS:
        print(f"\n{name}")
        run(name)
