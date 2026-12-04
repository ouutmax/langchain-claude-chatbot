import pytest

from app.audit_logger import AuditLogger
from app.governed_chatbot import GovernedChatbot
from app.human_review import (HUMAN_REVIEW_MESSAGE, REVIEW_QUEUE, ReviewStatus,
                              check_requires_review, resolve_review)
from tests.helpers import FakeChain


@pytest.mark.parametrize("text, category", [
    ("Should this customer receive a loan?", "financial_decision"),
    ("I want a refund for the broken chair", "financial_decision"),
    ("Can you give me a 30% discount on the sofa?", "financial_decision"),
    ("Is this baby product safe for a 3 month old?", "child_safety"),
    ("Is this grocery item safe if I have a nut allergy?", "health"),
    ("I will sue your shop", "legal_complaint"),
    ("Please delete my account", "account_action"),
    ("Хочу возврат денег за рюкзак", "financial_decision"),
])
def test_sensitive_requests_go_to_human(text, category):
    d = check_requires_review(text)
    assert d.requires_review
    assert d.status == ReviewStatus.PENDING_REVIEW
    assert category in d.categories
    assert REVIEW_QUEUE[d.ticket_id]["status"] == ReviewStatus.PENDING_REVIEW


@pytest.mark.parametrize("text", [
    "Which office chairs do you have?",
    "What materials are the earrings made of?",
    "Do you sell LED light bulbs?",
])
def test_product_questions_answered_by_ai(text):
    d = check_requires_review(text)
    assert not d.requires_review and d.status == ReviewStatus.NOT_REQUIRED


def test_ai_is_not_called_for_review_requests(tmp_path):
    chain = FakeChain()
    bot = GovernedChatbot(chain, AuditLogger(tmp_path / "a.log"))
    res = bot({"question": "Should this customer receive a loan?", "chat_history": []})
    assert res["status"] == "PENDING_REVIEW"
    assert res["answer"] == HUMAN_REVIEW_MESSAGE
    assert res["ticket_id"].startswith("REV-")
    assert chain.calls == []  # neither OpenAI nor Claude was asked


def test_reviewer_can_resolve_ticket():
    d = check_requires_review("I need a refund")
    assert resolve_review(d.ticket_id, approved=True, reviewer="support_lead") == ReviewStatus.APPROVED
    assert REVIEW_QUEUE[d.ticket_id]["reviewer"] == "support_lead"


def test_unknown_ticket_raises():
    with pytest.raises(KeyError):
        resolve_review("REV-NOPE", approved=True, reviewer="x")
