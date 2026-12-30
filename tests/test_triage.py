import pytest

from helpers import FakeLLM
from outboundiq.triage import triage


@pytest.mark.parametrize("text", [
    "Please remove me from your list.",
    "STOP",
    "Stop emailing me.",
    "Do not contact us again",
])
def test_opt_out_uses_rule_not_llm(text):
    assert triage(None, text) == ("unsubscribe", "rule")


def test_out_of_office_uses_rule():
    assert triage(None, "Automatic reply: I am on annual leave.") == ("out_of_office", "rule")


def test_other_replies_go_to_the_llm():
    assert triage(FakeLLM("Positive"), "Can we talk on Tuesday?") == ("positive", "llm")


def test_unexpected_llm_answer_goes_to_a_person():
    assert triage(FakeLLM("maybe"), "Hmm") == ("unclear", "llm")
