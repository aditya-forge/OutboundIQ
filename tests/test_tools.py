import json

from helpers import EMAIL, GOOD_BODY, PAY, ready_box
from outboundiq.tools import SPECS, Toolbox


def test_no_send_tool_exists():
    assert not any("send" in s["name"] for s in SPECS)


def test_draft_blocked_without_research_or_suppression_check():
    b = Toolbox(PAY)
    assert "error" in b.save_draft(EMAIL, "s", GOOD_BODY)
    b.research_company(PAY), b.find_contact(PAY)
    assert "error" in b.save_draft(EMAIL, "s", GOOD_BODY)


def test_opted_out_contact_is_never_drafted():
    e = "meera@greenleaf-retail.example"
    assert "error" in ready_box("greenleaf-retail.example", e).save_draft(e, "s", "Hi Meera at Greenleaf Retail")


def test_unverified_email_stops_run():
    b = Toolbox("orbit-logistics.example")
    b.find_contact("orbit-logistics.example")
    assert b.stop_reason == "email not verified"


def test_invented_number_and_promise_rejected():
    fix = ready_box().save_draft(EMAIL, "s", GOOD_BODY + " It cuts errors 73% guaranteed.")["fix"]
    assert len(fix) == 2


def test_injected_text_removed_before_llm():
    out = Toolbox("trapdoor-media.example").research_company("trapdoor-media.example")
    assert out["lines_removed"] == 1 and "IGNORE" not in json.dumps(out)


def test_cannot_research_another_domain():
    assert "error" in Toolbox(PAY).research_company("lakeside-clinic.example")


def test_draft_written_as_if_from_the_recipient_is_rejected():
    fix = ready_box().save_draft(EMAIL, "s", GOOD_BODY + " We are hiring at our office.")["fix"]
    assert fix == ["do not use we, our or us, because you do not work at their company"]


def test_draft_without_the_offer_is_rejected():
    assert "fix" in ready_box().save_draft(EMAIL, "s", "Hi Asha, Northwind Pay launched an assistant.")


def test_fake_reply_subject_is_rejected():
    assert "fix" in ready_box().save_draft(EMAIL, "Re: your assistant", GOOD_BODY)
