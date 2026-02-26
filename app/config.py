from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gmail_user: str
    gmail_app_password: str
    slack_webhook_url: str
    imap_host: str
    imap_port: int
    mailbox: str
    state_db_path: Path
    phrase_config_path: Path
    poll_fallback_seconds: int
    reconnect_base_seconds: int
    reconnect_max_seconds: int
    max_retries_slack: int
    retry_base_seconds: float
    max_alerts_per_minute: int
    snippet_length: int


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_settings(env_file: str | None = None) -> Settings:
    if env_file:
        load_dotenv(env_file)
    else:
        load_dotenv()

    return Settings(
        gmail_user=_required_env("GMAIL_USER"),
        gmail_app_password=_required_env("GMAIL_APP_PASSWORD"),
        slack_webhook_url=_required_env("SLACK_WEBHOOK_URL"),
        imap_host=os.getenv("IMAP_HOST", "imap.gmail.com"),
        imap_port=int(os.getenv("IMAP_PORT", "993")),
        mailbox=os.getenv("MAILBOX", "INBOX"),
        state_db_path=Path(os.getenv("STATE_DB_PATH", "./data/state.db")),
        phrase_config_path=Path(os.getenv("PHRASE_CONFIG_PATH", "./config/phrases.txt")),
        poll_fallback_seconds=int(os.getenv("POLL_FALLBACK_SECONDS", "60")),
        reconnect_base_seconds=int(os.getenv("RECONNECT_BASE_SECONDS", "2")),
        reconnect_max_seconds=int(os.getenv("RECONNECT_MAX_SECONDS", "300")),
        max_retries_slack=int(os.getenv("SLACK_MAX_RETRIES", "4")),
        retry_base_seconds=float(os.getenv("SLACK_RETRY_BASE_SECONDS", "1.5")),
        max_alerts_per_minute=int(os.getenv("MAX_ALERTS_PER_MINUTE", "30")),
        snippet_length=int(os.getenv("SNIPPET_LENGTH", "280")),
    )
