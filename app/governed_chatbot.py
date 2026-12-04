"""Governance wrapper around the original LangChain ConversationalRetrievalChain.

Usage in main.py:
    from conversation_chain import chatbot
    governed = GovernedChatbot(chatbot)
    result = governed({"question": text, "chat_history": history})

Order of controls:
  1. audit USER_REQUEST_RECEIVED
  2. input length limit           -> block
  3. prompt-injection guard       -> block
  4. PII masking (question + history) BEFORE OpenAI/Anthropic see anything
  5. human review check           -> PENDING_REVIEW, the chain is NOT called
  6. call the chain, label the answer as AI-generated, audit AI_RESPONSE_GENERATED
"""
import uuid

from app.audit_logger import AuditLogger
from app.human_review import HUMAN_REVIEW_MESSAGE, check_requires_review
from app.privacy import mask_pii
from app.prompt_guard import MAX_INPUT_CHARS, detect_injection, is_too_long

AI_LABEL = "🤖 AI-generated answer, may contain mistakes: "
BLOCKED_MESSAGE = "Sorry, I can only help with questions about our products."
TOO_LONG_MESSAGE = f"Your message is too long. Please keep it under {MAX_INPUT_CHARS} characters."


class GovernedChatbot:
    def __init__(self, chain, logger: AuditLogger | None = None):
        self.chain = chain
        self.logger = logger or AuditLogger()

    def _result(self, question, answer, status, **extra):
        return {"question": question, "answer": answer, "status": status, **extra}

    def __call__(self, inputs: dict) -> dict:
        sid = uuid.uuid4().hex[:8]
        question = inputs.get("question", "")
        history = inputs.get("chat_history", [])
        self.logger.log("USER_REQUEST_RECEIVED", sid, length=len(question))

        if is_too_long(question):
            self.logger.log("GOVERNANCE_CONTROL_TRIGGERED", sid, control="INPUT_LENGTH_LIMIT")
            return self._result("[message too long]", TOO_LONG_MESSAGE, "BLOCKED")

        masked = mask_pii(question)
        if masked.pii_detected:
            self.logger.log("PII_MASKED", sid, types=masked.found)
            self.logger.log("GOVERNANCE_CONTROL_TRIGGERED", sid, control="PII_PROTECTION")

        hits = detect_injection(masked.text)
        if hits:
            self.logger.log("GOVERNANCE_CONTROL_TRIGGERED", sid,
                            control="PROMPT_INJECTION_GUARD", patterns=len(hits))
            return self._result(masked.text, BLOCKED_MESSAGE, "BLOCKED")

        review = check_requires_review(masked.text)
        if review.requires_review:
            self.logger.log("HUMAN_REVIEW_REQUESTED", sid, ticket_id=review.ticket_id,
                            categories=review.categories)
            self.logger.log("GOVERNANCE_CONTROL_TRIGGERED", sid, control="HUMAN_OVERSIGHT")
            return self._result(masked.text, HUMAN_REVIEW_MESSAGE, review.status.value,
                                ticket_id=review.ticket_id)

        safe_history = [(mask_pii(q).text, mask_pii(a).text) for q, a in history]
        out = self.chain({"question": masked.text, "chat_history": safe_history})
        answer = out.get("answer", "")
        self.logger.log("AI_RESPONSE_GENERATED", sid, response_length=len(answer))
        return self._result(masked.text, AI_LABEL + answer, "ANSWERED")
