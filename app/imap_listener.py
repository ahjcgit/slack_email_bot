from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import imaplib
import logging
import random
import time
from typing import Iterable

from app.config import Settings
from app.message_parser import parse_email_bytes
from app.models import EmailMessage


class ImapIdleListener:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._logger = logging.getLogger(__name__)
        self._imap: imaplib.IMAP4_SSL | None = None

    def connect(self) -> None:
        self._imap = imaplib.IMAP4_SSL(self._settings.imap_host, self._settings.imap_port)
        self._imap.login(self._settings.gmail_user, self._settings.gmail_app_password)
        status, _ = self._imap.select(self._settings.mailbox)
        if status != "OK":
            raise RuntimeError(f"Failed to select mailbox: {self._settings.mailbox}")
        self._logger.info("IMAP connected", extra={"mailbox": self._settings.mailbox})

    def close(self) -> None:
        if not self._imap:
            return
        try:
            self._imap.logout()
        except Exception:
            pass
        self._imap = None

    def _ensure_connection(self) -> imaplib.IMAP4_SSL:
        if self._imap is None:
            self.connect()
        assert self._imap is not None
        return self._imap

    def _search_unseen_uids(self) -> list[str]:
        imap = self._ensure_connection()
        status, data = imap.uid("search", None, "UNSEEN")
        if status != "OK" or not data:
            return []
        raw_uids = data[0].decode("utf-8", errors="ignore").strip()
        if not raw_uids:
            return []
        return raw_uids.split()

    def _fetch_message(self, uid: str) -> EmailMessage | None:
        imap = self._ensure_connection()
        status, data = imap.uid("fetch", uid, "(RFC822)")
        if status != "OK" or not data:
            self._logger.warning("Failed to fetch message", extra={"uid": uid})
            return None

        raw_email = None
        for item in data:
            if isinstance(item, tuple) and len(item) >= 2:
                raw_email = item[1]
                break

        if raw_email is None:
            return None

        message_id, from_addr, subject, body_text = parse_email_bytes(raw_email)
        if not message_id:
            message_id = f"uid-{uid}"

        return EmailMessage(
            uid=uid,
            message_id=message_id,
            from_addr=from_addr,
            subject=subject,
            body_text=body_text,
            internal_date=datetime.now(timezone.utc),
        )

    @staticmethod
    def build_fingerprint(message: EmailMessage) -> str:
        text = f"{message.message_id}|{message.subject}|{message.internal_date.isoformat()}"
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def poll_once(self) -> Iterable[EmailMessage]:
        for uid in self._search_unseen_uids():
            msg = self._fetch_message(uid)
            if msg:
                yield msg

    def run_forever(self):
        backoff = self._settings.reconnect_base_seconds
        while True:
            try:
                self._ensure_connection()
                for message in self.poll_once():
                    yield message
                time.sleep(self._settings.poll_fallback_seconds)
                backoff = self._settings.reconnect_base_seconds
            except KeyboardInterrupt:
                raise
            except Exception as exc:
                self._logger.warning("IMAP listener error; reconnecting", extra={"error": str(exc)})
                self.close()
                jitter = random.uniform(0, 0.5)
                time.sleep(backoff + jitter)
                backoff = min(backoff * 2, self._settings.reconnect_max_seconds)
