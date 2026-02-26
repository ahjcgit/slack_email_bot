from pathlib import Path

from app.phrase_matcher import PhraseMatcher


def test_phrase_matcher_case_insensitive_match() -> None:
    matcher = PhraseMatcher(["urgent billing issue"])
    result = matcher.evaluate("Need help", "This is an URGENT BILLING ISSUE for account")
    assert result.matched is True
    assert result.phrase == "urgent billing issue"


def test_phrase_matcher_no_match() -> None:
    matcher = PhraseMatcher(["customer escalation"])
    result = matcher.evaluate("FYI", "Routine update")
    assert result.matched is False


def test_phrase_matcher_from_file(tmp_path: Path) -> None:
    phrase_file = tmp_path / "phrases.txt"
    phrase_file.write_text("# comment\nproduction outage\n", encoding="utf-8")
    matcher = PhraseMatcher.from_file(phrase_file)
    result = matcher.evaluate("prod", "There is a production outage now")
    assert result.matched is True
