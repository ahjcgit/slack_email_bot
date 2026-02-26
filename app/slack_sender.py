from __future__ import annotations

from collections import deque
from datetime import datetime, timedelta, timezone
import logging
import random
import time

import requests

from app.models import EmailMessage


class SlackSender:
    def __init__(
        self,
        webhook_url: str,
        max_retries: int,
        retry_base_seconds: float,
        max_alerts_per_minute: int,
        snippet_length: int,
    ) -> None:
        self._webhook_url = webhook_url
        self._max_retries = max_retries
        self._retry_base_seconds = retry_base_seconds
        self._max_alerts_per_minute = max_alerts_per_minute
        self._snippet_length = snippet_length
        self._recent_alert_times: deque[datetime] = deque()
        self._logger = logging.getLogger(__name__)

    def _check_rate_limit(self) -> bool:
        now = datetime.now(timezone.utc)
        one_minute_ago = now - timedelta(minutes=1)
        while self._recent_alert_times and self._recent_alert_times[0] < one_minute_ago:
            self._recent_alert_times.popleft()

        if len(self._recent_alert_times) >= self._max_alerts_per_minute:
            return False

        self._recent_alert_times.append(now)
        return True

    def _build_payload(self, email: EmailMessage, matched_phrase: str) -> dict:
        snippet = (email.body_text or "").strip().replace("\n", " ")
        if len(snippet) > self._snippet_length:
            snippet = snippet[: self._snippet_length - 3] + "..."

        text = (
            f":mailbox_with_mail: Gmail phrase match `{matched_phrase}`\n"
            f"*From:* {email.from_addr}\n"
            f"*Subject:* {email.subject}\n"
            f"*Snippet:* {snippet or '(empty body)'}"
        )
        return {"text": text}

    def send_alert(self, email: EmailMessage, matched_phrase: str) -> None:
        if not self._check_rate_limit():
            self._logger.warning("Rate limit reached; dropping alert", extra={"message_id": email.message_id})
            return

        payload = self._build_payload(email, matched_phrase)

        for attempt in range(1, self._max_retries + 1):
            try:
                response = requests.post(self._webhook_url, json=payload, timeout=10)
                if response.status_code < 300:
                    self._logger.info("Slack alert sent", extra={"message_id": email.message_id})
                    return

                self._logger.warning(
                    "Slack response not successful",
                    extra={"status_code": response.status_code, "body": response.text[:200]},
                )
            except requests.RequestException as exc:
                self._logger.warning("Slack send failed", extra={"error": str(exc), "attempt": attempt})

            if attempt < self._max_retries:
                delay = min(self._retry_base_seconds * (2 ** (attempt - 1)), 30.0)
                delay = delay + random.uniform(0.0, 0.4)
                time.sleep(delay)

        raise RuntimeError("Failed to send Slack alert after retries")
