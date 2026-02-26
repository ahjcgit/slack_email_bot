from pathlib import Path

from app.state_store import StateStore


def test_state_store_dedupe(tmp_path: Path) -> None:
    db_path = tmp_path / "state.db"
    store = StateStore(db_path)
    try:
        fp = "abc123"
        assert store.has_seen(fp) is False
        store.mark_seen(fp, "<id-1>")
        assert store.has_seen(fp) is True
    finally:
        store.close()
