"""Human approval step. Records a decision for each draft and still sends nothing."""
import json

PENDING = "needs_human_approval"
DECISIONS = {"y": "approved", "n": "rejected"}


def review(path, ask=input):
    queue = json.loads(path.read_text(encoding="utf-8"))
    for draft in queue:
        if draft["status"] != PENDING:
            continue
        print(f"\nTo: {draft['to']}\nSubject: {draft['subject']}\n\n{draft['body']}\n")
        answer = ask("Approve? [y = yes, n = no, Enter = decide later] ").strip().lower()
        draft["status"] = DECISIONS.get(answer, PENDING)
        path.write_text(json.dumps(queue, indent=2), encoding="utf-8")
    return queue
