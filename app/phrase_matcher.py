from __future__ import annotations

from pathlib import Path
import re

from app.models import MatchResult


class PhraseMatcher:
    def __init__(self, phrases: list[str], regex_mode: bool = False) -> None:
        cleaned = [p.strip() for p in phrases if p.strip()]
        if not cleaned:
            raise ValueError("At least one phrase must be configured")
        self._phrases = cleaned
        self._regex_mode = regex_mode
        self._patterns = [re.compile(p, re.IGNORECASE) for p in cleaned] if regex_mode else []

    @classmethod
    def from_file(cls, path: Path) -> "PhraseMatcher":
        if not path.exists():
            raise FileNotFoundError(f"Phrase config file not found: {path}")
        phrases = [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
        return cls(phrases)

    def evaluate(self, subject: str, body_text: str) -> MatchResult:
        content = f"{subject}\n{body_text}"
        if self._regex_mode:
            for idx, pattern in enumerate(self._patterns):
                if pattern.search(content):
                    return MatchResult(matched=True, phrase=self._phrases[idx])
            return MatchResult(matched=False)

        content_lower = content.lower()
        for phrase in self._phrases:
            if phrase.lower() in content_lower:
                return MatchResult(matched=True, phrase=phrase)
        return MatchResult(matched=False)
