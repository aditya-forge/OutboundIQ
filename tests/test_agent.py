from helpers import EMAIL, GOOD_BODY, PAY, FakeLLM
from outboundiq.agent import run_prospect
from outboundiq.config import MAX_STEPS

FULL_RUN = [
    ("research_company", {"domain": PAY}),
    ("find_contact", {"domain": PAY}),
    ("check_suppression", {"email": EMAIL}),
    ("save_draft", {"email": EMAIL, "subject": "Testing", "body": GOOD_BODY}),
]


def test_happy_path_queues_draft_for_human():
    r = run_prospect(FakeLLM(*FULL_RUN), PAY)
    assert r["draft"]["status"] == "needs_human_approval"
    assert "STOP" in r["draft"]["body"]


def test_early_stop_is_reminded_then_finishes():
    r = run_prospect(FakeLLM("Here is your email!", *FULL_RUN), PAY)
    assert r["draft"] and r["reminders"] == 1


def test_loop_stops_at_step_cap():
    r = run_prospect(FakeLLM(("research_company", {"domain": PAY})), PAY)
    assert r["steps"] == MAX_STEPS and r["draft"] is None


def test_never_claims_success_without_a_saved_draft():
    r = run_prospect(FakeLLM("Done, email sent!"), PAY)
    assert r["draft"] is None and "no draft" in r["trace"][-1]["content"]
