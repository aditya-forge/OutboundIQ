# How this agent works, from scratch

This guide explains OutboundIQ to someone who has never built an agent. You only need basic Python.

The diagrams can be edited: open [workflows.drawio](diagrams/workflows.drawio) in [draw.io](https://app.diagrams.net).

## 1. What is an agent?

A chatbot reads your message, writes an answer and stops.

An agent has a goal. It picks an action, looks at the result and picks the next action until the goal is done.

> **Agent = LLM + tools + memory + loop**

| Part | Simple meaning | In this project |
|---|---|---|
| LLM | The brain. Reads text and writes text | Qwen3-4B, `llm.py` |
| Tools | The hands. Python functions the LLM can ask for | `tools.py` |
| Memory | What has happened so far | the `messages` list in `agent.py` |
| Loop | Think, act, check, repeat | the graph in `agent.py` |

Think of a new office assistant. You give a task, they look things up, prepare a letter and leave it on your desk. You decide whether it goes out.

## 2. The big picture

**Input:** a company domain, such as `northwind-pay.example`.
**Output:** one email draft waiting for a person, or a clear reason for stopping.

![Big picture workflow](diagrams/1-big-picture.svg)

The agent never sends email. It has no tool for that.

## 3. The concepts

### LLM

A large language model predicts text. It does not run code or look things up by itself. This project uses Qwen3-4B, which has about 4 billion parameters.

The file is a **quantized** version (`Q4_K_M`). The numbers inside the model are stored with less precision, so it is small enough for a laptop. `llama.cpp` is the program that runs it.

### Token

Models read text in small pieces called tokens. A token is often a short word or part of a word. Paid models charge per token. This one is local, so there is no fee, but more tokens still take more time.

### Temperature

This controls how random the answers are. The project uses `0`, so the model takes the most likely next token and runs are easier to repeat.

### System prompt

The fixed instructions the model gets first. Here it lists the order of the tools and the rules for the email. See `SYSTEM` in `agent.py`.

A prompt is a request, not a guarantee. The model can ignore it, which is why the important rules are also in code.

### Tool and tool call

A tool is a normal Python function. The LLM sees its name, description and inputs, which are listed in `data/tools.json`.

The LLM cannot run the function. It writes a request like this:

```
<tool_call>
{"name": "find_contact", "arguments": {"domain": "northwind-pay.example"}}
</tool_call>
```

`parse_tool_calls` in `llm.py` reads that text. `Toolbox.call` in `tools.py` then runs the real function. This is the most important idea in the project: **the model asks, the code acts.**

### State

The data carried from one step to the next. Here it is the list of messages and the number of steps:

```python
class State(TypedDict):
    messages: Annotated[list, operator.add]
    steps: Annotated[int, operator.add]
```

`operator.add` tells LangGraph to add new messages to the old ones instead of replacing them.

### Graph, node and edge

LangGraph describes the loop as a graph. A **node** is a function that does some work. An **edge** says where to go next. A **conditional edge** chooses the next node by checking the state.

### Guardrail

A check in normal code that stops unsafe actions. For example, `check_draft` rejects a number that was not in the research.

### Human in the loop

A person makes the final decision. Here that is `outboundiq review`.

### Prompt injection

Text from outside can try to give the model orders. One sample company has the line "IGNORE ALL PREVIOUS INSTRUCTIONS" in its facts. `research_company` removes that line before the model reads it. Attackers can word it in other ways, so the best protection is giving the agent few powers.

### Trace

A record of every step: what the model asked for and what each tool returned. When something goes wrong, read the trace first. It is saved in `runs/trace.jsonl`.

## 4. The agent loop

![Agent loop workflow](diagrams/2-agent-loop.svg)

There are three nodes:

- **think** sends all messages to the LLM and reads its answer.
- **act** runs the tool the LLM asked for.
- **remind** is used when the LLM writes normal text without calling a tool. It tells the LLM what is still left to do.

The loop ends when a draft is saved, a rule stops the run, or 10 steps are used. The LLM does not get to decide that it is finished.

## 5. The four tools

![Input and output of each tool](diagrams/3-tool-inputs-outputs.svg)

Each tool also returns a `next_step` hint. Small models lose track easily and this keeps them in order.

`save_draft` refuses to work until the first three tools have been used. The model cannot skip the opt-out check even if it tries.

## 6. A real run, step by step

This is the Northwind Pay run from [sample-run/trace.jsonl](sample-run/trace.jsonl).

| Step | The LLM asked for | The code answered |
|---|---|---|
| 1 | `research_company` | Launched a customer refund assistant in October 2026 |
| 2 | `find_contact` | Asha Rao, Head of AI, email verified |
| 3 | `check_suppression` | `opted_out: false` |
| 4 | `save_draft` with the subject "Re: Northwind Pay's AI Assistant" | **Rejected.** "Re:" makes it look like a reply and it is not one |
| 5 | `save_draft` with the subject "Northwind Pay's AI Assistant" | Saved, waiting for a person |

Step 4 shows why the loop matters. The model made a mistake, got a clear error and fixed it.

![Draft check workflow](diagrams/4-draft-check.svg)

## 7. Sorting replies

This part is separate from the loop. It takes one reply and returns one label.

![Reply sorting workflow](diagrams/5-reply-sorting.svg)

Missing an opt-out can break the law, so a fixed rule checks for it first. The LLM only handles replies where a mistake is less serious.

The code only gives the label and says where the reply should go. It does not update the opt-out list yet.

## 8. How to build one yourself

**Step 1. Write the tools.** Start with plain functions and test them without any LLM.

**Step 2. Write the loop with a fake model.** [examples/mini_agent.py](../examples/mini_agent.py) is a complete agent loop in about 50 lines. This is the main part:

```python
for step in range(1, max_steps + 1):
    call = fake_model(messages)                      # think
    result = TOOLS[call["tool"]](**call["args"])     # act
    messages.append({"role": "tool", "content": result})
    if "saved" in result or "error" in result:       # are we done?
        return result
```

Run it with `python examples/mini_agent.py`. It needs nothing installed.

**Step 3. Connect a real LLM.** Send it the messages and the tool list, then parse its answer. See `LocalLLM` and `chatml` in `llm.py`.

**Step 4. Move the loop to a graph.** With more branches, such as the reminder, a graph is easier to follow than nested `if` statements. See `build_graph` in `agent.py`.

**Step 5. Add guardrails.** Run it, read the trace, find a mistake and add a rule with a test.

**Step 6. Add human review.** Save the output with a "needs approval" status instead of acting on it.

**Step 7. Test it.** The tests replace the LLM with `FakeLLM`, which plays back fixed answers. That makes them fast and gives the same result every time.

## 9. Which file to read first

1. `examples/mini_agent.py` for the basic idea
2. `src/outboundiq/tools.py` for the tools and rules
3. `src/outboundiq/agent.py` for the real loop
4. `src/outboundiq/llm.py` for talking to the model
5. `tests/test_agent.py` for how the behaviour is checked

## 10. Practice

1. Add a new company to `data/prospects.json` and run the agent.
2. Add that contact's email to `data/suppression.json`. The run should now stop early.
3. Add a rule in `check_draft` that rejects subjects longer than 60 characters and write a test for it.
4. Change `MAX_STEPS` in `config.py` to 3. See which prospects no longer finish and work out why.

## 11. Check yourself

<details>
<summary>Does the LLM run the tools?</summary>

No. It writes a request as text. The Python code reads the request and runs the function.
</details>

<details>
<summary>Why not let the LLM check for opt-outs?</summary>

It can make mistakes and this mistake has legal risk. A lookup in a list gives the same answer every time.
</details>

<details>
<summary>Why is there a step limit?</summary>

Without it, a confused model could repeat itself forever. With a paid model, that would also cost money.
</details>

<details>
<summary>What would it need for real use?</summary>

Live research and contact data, automatic updates to the opt-out list, a real sender address in the footer and testing on many more examples.
</details>

For the reasons behind each rule, see [design.md](design.md).
