"""Audit logging of AI-related events in JSON Lines format."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

EVENT_TYPES = {
    "USER_REQUEST_RECEIVED",
    "PII_MASKED",
    "HUMAN_REVIEW_REQUESTED",
    "AI_RESPONSE_GENERATED",
    "GOVERNANCE_CONTROL_TRIGGERED",
}

SENSITIVE_KEYS = {"password", "api_key", "apikey", "token", "secret", "authorization"}
_SECRET_RE = re.compile(r"(sk-[A-Za-z0-9_-]{10,}|ghp_[A-Za-z0-9]{10,}|Bearer\s+\S+)")

DEFAULT_LOG = os.getenv("AUDIT_LOG_PATH", "logs/audit.log")


def _sanitize(details: dict) -> dict:
    clean = {}
    for k, v in (details or {}).items():
        if k.lower() in SENSITIVE_KEYS:
            clean[k] = "[REDACTED]"
        elif isinstance(v, str):
            clean[k] = _SECRET_RE.sub("[REDACTED]", v)
        else:
            clean[k] = v
    return clean


class AuditLogger:
    def __init__(self, path: str | Path = DEFAULT_LOG):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event_type: str, session_id: str = "-", **details) -> dict:
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown event type: {event_type}")
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": event_type,
            "session_id": session_id,
            "details": _sanitize(details),
        }
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def read_events(self) -> list[dict]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
