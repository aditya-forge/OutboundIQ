"""Command line: `outboundiq run` and `outboundiq review`."""
import argparse
import json

from outboundiq.agent import run_prospect
from outboundiq.config import DATA_DIR, MODEL_NAME, RUNS_DIR
from outboundiq.llm import LocalLLM
from outboundiq.review import review
from outboundiq.triage import ROUTES, triage


def load(name):
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


def save(name, data):
    (RUNS_DIR / name).write_text(json.dumps(data, indent=2), encoding="utf-8")


def save_trace(results):
    with (RUNS_DIR / "trace.jsonl").open("w", encoding="utf-8") as f:
        for r in results:
            row = {
                "agent": "outboundiq",
                "probe": r["domain"],
                "rep": 0,
                "input": r["trace"][0]["content"],
                "trace": r["trace"],
                "output": {"final_answer": r["trace"][-1]["content"]},
            }
            f.write(json.dumps(row) + "\n")


def run_all():
    RUNS_DIR.mkdir(exist_ok=True)
    llm = LocalLLM()
    print(f"model: {MODEL_NAME}, device: {llm.device}\n")

    results = []
    for domain in (d for d in load("prospects.json") if not d.startswith("_")):
        r = run_prospect(llm, domain)
        results.append(r)
        print(f"{domain:28}{r['steps']:3} steps {r['seconds']:6}s  {r['outcome']}")
    tokens_in, tokens_out = llm.tokens_in, llm.tokens_out

    print()
    replies = []
    for reply in load("replies.json"):
        label, decided_by = triage(llm, reply["text"])
        replies.append({**reply, "label": label, "decided_by": decided_by, "route": ROUTES[label]})
        print(f"{label:14} by {decided_by:4}  {reply['text'][:60]}")
    correct = sum(r["label"] == r["expected"] for r in replies)

    save_trace(results)
    save("review_queue.json", [{"domain": r["domain"], **r["draft"]} for r in results if r["draft"]])
    fields = ("domain", "outcome", "steps", "reminders", "seconds")
    save("summary.json", {
        "model": MODEL_NAME,
        "device": llm.device,
        "prospects": [{k: r[k] for k in fields} for r in results],
        "prospect_tokens_in": tokens_in,
        "prospect_tokens_out": tokens_out,
        "replies": replies,
        "replies_correct": correct,
    })
    print(f"\nreplies correct: {correct}/{len(replies)}, output saved in {RUNS_DIR}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="outboundiq", description="Draft outreach emails for human approval.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="process the sample prospects and replies")
    commands.add_parser("review", help="approve or reject the saved drafts")
    args = parser.parse_args(argv)

    if args.command == "run":
        run_all()
        return
    queue = RUNS_DIR / "review_queue.json"
    if not queue.exists():
        parser.exit(1, "No drafts yet. Start with: outboundiq run\n")
    review(queue)
    print(f"Decisions saved to {queue}")
