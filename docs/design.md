# Design notes

## Who decides what

The LLM picks the next tool and writes the email. Plain Python decides anything where a mistake could hurt someone.

| Decision | Made by |
|---|---|
| Which tool to call next, wording of the draft | LLM |
| Is this contact allowed to be emailed | `check_suppression`, `find_contact` |
| Is the draft acceptable | `Toolbox.check_draft` |
| Is the run finished | graph edges in `agent.py` |
| Is a reply an opt-out | regex in `triage.py` |
| Can the email go out | a person, with `outboundiq review` |

## Draft rules

A draft is rejected, with the reasons sent back to the model, when it:

- uses an email address that did not come from `find_contact`
- does not greet the contact by first name or mention the company
- contains a number that is not in the research
- makes promises, offers discounts or leaves placeholders
- has a fake `Re:` or `Fwd:` subject
- is written as if the sender works at the prospect's company
- is longer than 120 words

## Problems found while building it

- A 1.5B model often wrote the email as chat text and stopped before saving it. The graph now sends a reminder with the next step, and the project uses Qwen3-4B instead.
- "Stop emailing me" was missed as an opt-out. The pattern is wider now and has a test.
- The final message could say something different from what was saved. The code now writes that line from the saved state.
- Text on a company page can contain instructions. Lines like "ignore all previous instructions" are removed before the model sees them. This is one simple pattern, not full protection. The stronger protection is that the agent has no send tool.
