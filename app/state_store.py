from __future__ import annotations

from pathlib import Path
import sqlite3


class StateStore:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS processed_messages (
                fingerprint TEXT PRIMARY KEY,
                message_id TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        self._conn.commit()

    def has_seen(self, fingerprint: str) -> bool:
        cur = self._conn.execute(
            "SELECT 1 FROM processed_messages WHERE fingerprint = ? LIMIT 1",
            (fingerprint,),
        )
        return cur.fetchone() is not None

    def mark_seen(self, fingerprint: str, message_id: str) -> None:
        self._conn.execute(
            "INSERT OR IGNORE INTO processed_messages(fingerprint, message_id) VALUES (?, ?)",
            (fingerprint, message_id),
        )
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()
