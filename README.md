# OutboundIQ

[![tests](https://github.com/aditya-forge/OutboundIQ/actions/workflows/tests.yml/badge.svg)](https://github.com/aditya-forge/OutboundIQ/actions/workflows/tests.yml)

An outbound prospecting agent built with LangGraph. Give it a company domain and it looks up the contact, checks for opt-outs, and writes one email draft for a person to approve. It runs on a local model, so there is no API key or usage fee.

It never sends email. There is no send tool in the code.

> This is a working prototype. All companies and people in `data/` are fictional, and research comes from a local file, not the web.

## How it works

```mermaid
flowchart LR
    A[Company domain] --> B[research_company]
    B --> C[find_contact]
    C -->|unverified email| X[Stop]
    C --> D[check_suppression]
    D -->|opted out| X
    D --> E[save_draft]
    E -->|breaks a rule| E
    E --> F[Human review]
```

The model chooses the tools and writes the draft. Opt-outs, unverified emails, invented numbers and the step limit are handled by normal code. See [docs/design.md](docs/design.md) for the reasons.

It also sorts replies into positive, objection, out of office and unsubscribe. Unsubscribe is matched by a rule before the model is asked.

## Setup

You need Python 3.11 or newer, about 3 GB of disk space, and [llama.cpp](https://github.com/ggml-org/llama.cpp/releases).

```bash
git clone https://github.com/aditya-forge/OutboundIQ.git
cd OutboundIQ
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
```

Download the model (2.5 GB):

```bash
curl -L --create-dirs -o models/Qwen3-4B-Q4_K_M.gguf https://huggingface.co/Qwen/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf
```

In Windows PowerShell, type `curl.exe` instead of `curl`.

Then unzip a llama.cpp release into `bin/llama`, or put `llama-server` on your PATH.

## Usage

```bash
outboundiq run       # process the sample prospects and replies
outboundiq review    # approve or reject each draft
```

Results are saved in `runs/`.

| Variable | Default |
|---|---|
| `OUTBOUNDIQ_MODEL` | `models/Qwen3-4B-Q4_K_M.gguf` |
| `OUTBOUNDIQ_LLAMA_SERVER` | found in `bin/llama` or on PATH |
| `OUTBOUNDIQ_PORT` | `8137` |

## Sample run

Qwen3-4B on a laptop CPU, 30 December 2026. Full output is in [docs/sample-run](docs/sample-run).

| Prospect | Result | Time |
|---|---|---|
| Northwind Pay | draft queued | 41.7 s |
| Lakeside Clinic | draft queued | 21.9 s |
| Greenleaf Retail | stopped, contact opted out | 9.6 s |
| Orbit Logistics | stopped, email not verified | 5.6 s |
| Trapdoor Media | draft queued | 21.6 s |

All 8 sample replies were labelled correctly. That is a small set, so it does not say much about accuracy on real replies.

## Tests

```bash
pytest
```

The tests use a scripted fake model, so they take about a second and need no download.

The recorded run can also be checked with [agentest](https://github.com/srpadmanabhuni/agentest):

```bash
agentest std import runs/trace.jsonl --dialect langgraph_msgs --tools data/tools.json --service outboundiq --out runs/trace.otlp.jsonl
agentest std run --otlp runs/trace.otlp.jsonl --tools data/tools.json --format md
```

The sample run gives 24 pass, 0 fail and 105 not applicable.

## Project layout

```
src/outboundiq/
  agent.py     LangGraph loop
  tools.py     tools and draft rules
  llm.py       llama.cpp server and prompt format
  triage.py    reply sorting
  review.py    human approval
  cli.py       command line
  config.py    paths and limits
tests/         pytest suite
data/          fictional prospects, replies and opt-out list
docs/          design notes and sample run
```

## Limitations

- Research and contact lookup read `data/prospects.json`. Real use needs live data sources.
- Unsubscribe replies are labelled but not yet added to the suppression list automatically.
- The email footer needs a real sender name and postal address.
- Only tested end to end on Windows. The tests also run on Linux.
