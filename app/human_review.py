"""Human oversight: requests that need a human decision are not answered by the AI.

Triggers are tailored to this e-commerce support bot: money (refunds, compensation,
discounts, loans/instalments), child-product safety, health/allergy questions about
grocery products, legal complaints and account actions.
"""
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum


class ReviewStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING_REVIEW = "PENDING_REVIEW"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


HUMAN_REVIEW_MESSAGE = (
    "This request requires human review. A support specialist will contact you shortly."
)

TRIGGERS = {
    "financial_decision": [
        r"\bloan\b", r"\bcredit\b(?! card)", r"\binstal+ments?\b", r"\brefund\w*", r"\bmoney back\b",
        r"\bchargeback\b", r"\bcompensat\w*", r"\bdiscount\b", r"\bprice match\b",
        r"кредит", r"рассрочк", r"возврат", r"компенсац", r"скидк",
    ],
    "child_safety": [
        r"\b(safe|safety|dangerous)\b.*\b(baby|babies|child|children|kid|kids|infant|toddler)",
        r"\b(baby|babies|child|children|kid|kids|infant|toddler)\b.*\b(safe|safety|dangerous)\b",
        r"безопас\w*.*(ребен|ребён|малыш|младен)", r"(ребен|ребён|малыш|младен)\w*.*безопас",
    ],
    "health": [
        r"\ballerg\w*", r"\bgluten\b", r"\bdiabet\w*", r"\bpregnan\w*", r"\bdosage\b",
        r"аллерг", r"беремен", r"диабет",
    ],
    "legal_complaint": [
        r"\blawsuit\b", r"\bsue\b", r"\blawyer\b", r"\bconsumer protection\b",
        r"суд", r"юрист", r"претензи",
    ],
    "account_action": [
        r"\b(delete|close|block)\b.*\baccount\b", r"\bcancel\b.*\border\b",
        r"удал\w* аккаунт", r"отмен\w* заказ",
    ],
}
_COMPILED = {c: [re.compile(p, re.IGNORECASE) for p in ps] for c, ps in TRIGGERS.items()}


@dataclass
class ReviewDecision:
    requires_review: bool
    status: ReviewStatus
    categories: list
    ticket_id: str | None = None


# Simulated human review queue (stands in for an operator dashboard)
REVIEW_QUEUE: dict[str, dict] = {}


def check_requires_review(text: str) -> ReviewDecision:
    cats = [c for c, pats in _COMPILED.items() if any(p.search(text or "") for p in pats)]
    if not cats:
        return ReviewDecision(False, ReviewStatus.NOT_REQUIRED, [])
    ticket_id = f"REV-{uuid.uuid4().hex[:8].upper()}"
    REVIEW_QUEUE[ticket_id] = {
        "status": ReviewStatus.PENDING_REVIEW,
        "categories": cats,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "request": text,  # already PII-masked by the caller
    }
    return ReviewDecision(True, ReviewStatus.PENDING_REVIEW, cats, ticket_id)


def resolve_review(ticket_id: str, approved: bool, reviewer: str) -> ReviewStatus:
    if ticket_id not in REVIEW_QUEUE:
        raise KeyError(ticket_id)
    status = ReviewStatus.APPROVED if approved else ReviewStatus.REJECTED
    REVIEW_QUEUE[ticket_id].update(status=status, reviewer=reviewer,
                                   resolved_at=datetime.now(timezone.utc).isoformat())
    return status
