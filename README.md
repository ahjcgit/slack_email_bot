# Gmail Slack Alert

Self-hosted Python worker that monitors Gmail for configured phrases and posts Slack alerts.

## Features

- Phrase matching against email subject + body
- SQLite dedupe to avoid duplicate alerts
- Slack webhook delivery with retry/backoff
- Runtime reconnect handling for IMAP failures
- systemd deployment support

## Prerequisites

- Python 3.10+
- Gmail account with 2FA and app password
- Slack Incoming Webhook URL

## Setup

1. Create virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
pip install pytest
```

2. Create configuration:

```bash
cp .env.example .env
```

Fill required variables in `.env`:
- `GMAIL_USER`
- `GMAIL_APP_PASSWORD`
- `SLACK_WEBHOOK_URL`

3. Edit phrase rules in `config/phrases.txt` (one phrase per line).

4. Run locally:

```bash
python -m app.main
```

## systemd Deployment

1. Copy project to `/opt/gmail-slack-alert`.
2. Create Linux user `alertbot`.
3. Copy `deploy/gmail-slack-alert.service` to `/etc/systemd/system/`.
4. Ensure `/opt/gmail-slack-alert/.env` exists and `/opt/gmail-slack-alert/data` is writable by `alertbot`.
5. Enable and start service:

```bash
sudo systemctl daemon-reload
sudo systemctl enable gmail-slack-alert
sudo systemctl start gmail-slack-alert
```

6. Verify:

```bash
systemctl status gmail-slack-alert
./deploy/healthcheck.sh
```

## Testing Checklist

- Send non-matching test email -> no Slack alert
- Send matching phrase in subject -> one Slack alert
- Send matching phrase in body -> one Slack alert
- Restart service -> no duplicate for already-processed message
- Simulate Slack 5xx -> retries occur
- Simulate IMAP disconnect -> reconnect occurs and monitoring resumes

## Notes

- Keep `.env` out of version control.
- Adjust `MAX_ALERTS_PER_MINUTE` for channel noise control.
- Default mailbox is `INBOX`; change via `MAILBOX` if needed.
