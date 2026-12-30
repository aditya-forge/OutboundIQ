import json

from outboundiq.review import review


def test_decisions_are_saved_and_enter_leaves_draft_pending(tmp_path):
    path = tmp_path / "queue.json"
    draft = {"to": "a@b.example", "subject": "Hi", "body": "Hello", "status": "needs_human_approval"}
    path.write_text(json.dumps([draft, draft, draft]), encoding="utf-8")
    answers = iter(["y", "n", ""])

    review(path, ask=lambda _: next(answers))

    saved = [d["status"] for d in json.loads(path.read_text(encoding="utf-8"))]
    assert saved == ["approved", "rejected", "needs_human_approval"]
