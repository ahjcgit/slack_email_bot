from __future__ import annotations

from datetime import datetime, timezone
from email import policy
from email.header import decode_header, make_header
from email.message import Message
from email.parser import BytesParser


def parse_subject(message: Message) -> str:
    raw_subject = message.get("Subject", "")
    if not raw_subject:
        return "(no subject)"
    try:
        return str(make_header(decode_header(raw_subject))).strip() or "(no subject)"
    except Exception:
        return raw_subject


def parse_from(message: Message) -> str:
    return message.get("From", "unknown")


def parse_message_id(message: Message) -> str:
    return message.get("Message-ID", "") or ""


def _extract_from_part(message: Message, preferred: str) -> str:
    if not message.is_multipart():
        return ""
    for part in message.walk():
        if part.get_content_type() != preferred:
            continue
        if part.get_content_disposition() == "attachment":
            continue
        try:
            payload = part.get_payload(decode=True)
            if payload is None:
                continue
            charset = part.get_content_charset() or "utf-8"
            return payload.decode(charset, errors="replace")
        except Exception:
            continue
    return ""


def parse_body_text(message: Message) -> str:
    if message.is_multipart():
        text_body = _extract_from_part(message, "text/plain")
        if text_body:
            return text_body
        html_body = _extract_from_part(message, "text/html")
        if html_body:
            return html_body
        return ""

    try:
        payload = message.get_payload(decode=True)
        if payload is None:
            return ""
        charset = message.get_content_charset() or "utf-8"
        return payload.decode(charset, errors="replace")
    except Exception:
        return ""


def parse_email_bytes(raw_email: bytes) -> tuple[str, str, str, str]:
    msg = BytesParser(policy=policy.default).parsebytes(raw_email)
    return (
        parse_message_id(msg),
        parse_from(msg),
        parse_subject(msg),
        parse_body_text(msg),
    )


def parse_internal_date(raw_value: bytes | str | None) -> datetime:
    # Gmail IMAP INTERNALDATE parsing is optional in this service; fall back to now.
    if raw_value:
        try:
            text = raw_value.decode() if isinstance(raw_value, bytes) else raw_value
            return datetime.fromisoformat(text)
        except Exception:
            pass
    return datetime.now(timezone.utc)
