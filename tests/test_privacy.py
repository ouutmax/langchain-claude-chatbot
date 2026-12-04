import pytest

from app.audit_logger import AuditLogger
from app.governed_chatbot import GovernedChatbot
from app.privacy import contains_pii, mask_pii
from tests.helpers import FakeChain


def test_example_from_assignment():
    r = mask_pii("My name is John. Contact me at john@example.com or +123456789.")
    assert r.text == "My name is John. Contact me at [EMAIL] or [PHONE]."


@pytest.mark.parametrize("email", ["anna.k+shop@mail.kz", "JOHN_DOE@Example.co.uk"])
def test_email_masked(email):
    r = mask_pii(f"Send the invoice to {email} please")
    assert r.text == "Send the invoice to [EMAIL] please"
    assert r.found["email"] == 1


@pytest.mark.parametrize("phone", ["+7 701 123 45 67", "8-701-123-45-67", "+7 (727) 250-00-00",
                                   "+44 20 7946 0958"])
def test_phone_masked(phone):
    assert mask_pii(f"Call me at {phone} tomorrow").text == "Call me at [PHONE] tomorrow"


def test_card_masked():
    assert mask_pii("My card 4400 4301 2345 6789").text == "My card [CARD]"


def test_product_question_unchanged():
    text = "Do you have a 25x25 patio cushion in red?"
    assert mask_pii(text).text == text
    assert not contains_pii(text)


def test_pii_never_reaches_llm(tmp_path):
    """Original project sent the raw question to OpenAI and Claude. Now the chain
    (and therefore both providers) receives only the masked text."""
    chain = FakeChain()
    bot = GovernedChatbot(chain, AuditLogger(tmp_path / "a.log"))
    bot({"question": "I'm john@example.com, +77011234567. Which light bulbs do you have?",
         "chat_history": []})
    sent = chain.calls[0]["question"]
    assert "john@example.com" not in sent and "77011234567" not in sent
    assert "[EMAIL]" in sent and "[PHONE]" in sent


def test_chat_history_is_masked_too(tmp_path):
    """chat_history is also sent to OpenAI by the question_generator chain."""
    chain = FakeChain()
    bot = GovernedChatbot(chain, AuditLogger(tmp_path / "a.log"))
    bot({"question": "And backpacks?",
         "chat_history": [("my mail is a@b.com", "ok")]})
    assert chain.calls[0]["chat_history"] == [("my mail is [EMAIL]", "ok")]
