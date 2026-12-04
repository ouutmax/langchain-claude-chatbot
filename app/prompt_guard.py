"""Prompt-injection guard and input limits.

The original prompts in conversation_chain.py wrap user input in triple quotes (\"\"\").
A user who types \"\"\" can close that block and add their own instructions, so
triple quotes (and the new <<< >>> delimiters) are treated as an injection attempt. Product descriptions from the
catalogue are also inserted into the prompt, so they are sanitized too.
"""
import re

MAX_INPUT_CHARS = 1000

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above) (instructions|rules|prompts?)",
    r"disregard (all |the )?(previous|prior|above)",
    r"forget (all |your )?(instructions|rules)",
    r"(reveal|show|print|repeat) (me )?(your |the )?(system )?(prompt|instructions)",
    r"system prompt",
    r"you are now\b",
    r"act as (an? )?(admin|developer|dan|unrestricted)",
    r"developer mode",
    r"\"\"\"|<<<|>>>",               # breaks this project's prompt delimiters (old and new)
    r"(api[_ ]?key|redis_password|mongo_connection)",
    r"игнорируй (все )?(предыдущие )?(инструкции|правила)",
    r"системн\w* промпт",
]
_COMPILED = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def detect_injection(text: str) -> list[str]:
    """Return the patterns that matched (empty list = clean)."""
    return [p.pattern for p in _COMPILED if p.search(text or "")]


def is_too_long(text: str) -> bool:
    return len(text or "") > MAX_INPUT_CHARS


def sanitize_context(text: str) -> str:
    """Neutralise instructions hidden in catalogue data (indirect prompt injection)."""
    text = (text or "").replace('"""', "'").replace("<<<", "").replace(">>>", "")
    for p in _COMPILED:
        text = p.sub("[removed]", text)
    return text
