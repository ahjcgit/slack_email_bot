from __future__ import annotations

import logging

from app.config import load_settings
from app.imap_listener import ImapIdleListener
from app.logging_config import configure_logging
from app.phrase_matcher import PhraseMatcher
from app.slack_sender import SlackSender
from app.state_store import StateStore


def run() -> None:
    configure_logging()
    settings = load_settings()
    logger = logging.getLogger(__name__)

    matcher = PhraseMatcher.from_file(settings.phrase_config_path)
    store = StateStore(settings.state_db_path)
    sender = SlackSender(
        webhook_url=settings.slack_webhook_url,
        max_retries=settings.max_retries_slack,
        retry_base_seconds=settings.retry_base_seconds,
        max_alerts_per_minute=settings.max_alerts_per_minute,
        snippet_length=settings.snippet_length,
    )
    listener = ImapIdleListener(settings)

    try:
        for message in listener.run_forever():
            match = matcher.evaluate(message.subject, message.body_text)
            if not match.matched:
                continue

            fingerprint = listener.build_fingerprint(message)
            if store.has_seen(fingerprint):
                continue

            sender.send_alert(message, match.phrase or "(unknown phrase)")
            store.mark_seen(fingerprint, message.message_id)
            logger.info("Processed matched message", extra={"message_id": message.message_id})
    finally:
        listener.close()
        store.close()


def main() -> None:
    run()


if __name__ == "__main__":
    main()
