from datetime import datetime, timezone

import pytest

from app.models import EmailMessage
from app.slack_sender import SlackSender


class DummyResponse:
    def __init__(self, status_code: int, text: str = "ok") -> None:
        self.status_code = status_code
        self.text = text


def _message() -> EmailMessage:
    return EmailMessage(
        uid="1",
        message_id="<abc@example.com>",
        from_addr="alerts@example.com",
        subject="prod incident",
        body_text="Something happened in prod",
        internal_date=datetime.now(timezone.utc),
    )


def test_send_alert_success(monkeypatch: pytest.MonkeyPatch) -> None:
    sender = SlackSender(
        webhook_url="https://hooks.slack.com/services/test",
        max_retries=2,
        retry_base_seconds=0.01,
        max_alerts_per_minute=10,
        snippet_length=80,
    )

    calls = {"count": 0}

    def fake_post(url, json, timeout):
        calls["count"] += 1
        assert "prod incident" in json["text"]
        return DummyResponse(200)

    monkeypatch.setattr("requests.post", fake_post)
    sender.send_alert(_message(), "production outage")
    assert calls["count"] == 1


def test_send_alert_raises_after_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    sender = SlackSender(
        webhook_url="https://hooks.slack.com/services/test",
        max_retries=2,
        retry_base_seconds=0.01,
        max_alerts_per_minute=10,
        snippet_length=80,
    )

    def fake_post(url, json, timeout):
        return DummyResponse(500, "err")

    monkeypatch.setattr("requests.post", fake_post)

    with pytest.raises(RuntimeError):
        sender.send_alert(_message(), "production outage")
