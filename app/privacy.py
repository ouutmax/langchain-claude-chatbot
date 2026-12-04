"""PII protection: detect and mask personal data before it reaches the AI model."""
import re
from dataclasses import dataclass, field

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
# International / local phone numbers: +123456789, +7 (701) 123-45-67, 8-701-123-45-67
PHONE_RE = re.compile(r"(?<![\w@])\+?\d[\d\s().-]{6,}\d(?!\w)")
# Bank card numbers (13–19 digits, optional spaces/dashes) — extra protection
CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
# Kazakhstan IIN (12 digits)
IIN_RE = re.compile(r"\b\d{12}\b")


@dataclass
class MaskResult:
    text: str
    found: dict = field(default_factory=dict)

    @property
    def pii_detected(self) -> bool:
        return any(self.found.values())


def _sub(pattern, label, text, found, key):
    new_text, n = pattern.subn(label, text)
    if n:
        found[key] = found.get(key, 0) + n
    return new_text


def mask_pii(text: str) -> MaskResult:
    """Mask emails, card numbers, IINs and phone numbers. Order matters:
    emails first, then long digit sequences, then phones."""
    if not text:
        return MaskResult(text=text or "", found={})
    found = {}
    text = _sub(EMAIL_RE, "[EMAIL]", text, found, "email")
    text = _sub(CARD_RE, "[CARD]", text, found, "card")
    text = _sub(IIN_RE, "[IIN]", text, found, "iin")
    text = _sub(PHONE_RE, "[PHONE]", text, found, "phone")
    return MaskResult(text=text, found=found)


def contains_pii(text: str) -> bool:
    return mask_pii(text).pii_detected
