from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class EmailMessage:
    uid: str
    message_id: str
    from_addr: str
    subject: str
    body_text: str
    internal_date: datetime


@dataclass(frozen=True)
class MatchResult:
    matched: bool
    phrase: str | None = None
