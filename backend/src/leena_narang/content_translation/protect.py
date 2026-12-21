"""Shield acronyms and Jinja template variables from machine translation."""
from __future__ import annotations

import re

# Terms that must never be translated. Extend as needed.
KNOWN_TERMS = ["KPI", "YoY", "MoM", "QoQ", "YTD", "MTD", "ROI", "ARR", "MRR"]

# One regex, one pass: Jinja ({{ ... }} / {% ... %}), known terms, or any
# ALL-CAPS word of 2-6 letters (USA, SQL, CEO ...).
_PATTERN = re.compile(
    r"\{\{.*?\}\}|\{%.*?%\}"
    r"|\b(?:" + "|".join(re.escape(t) for t in KNOWN_TERMS) + r")\b"
    r"|\b[A-Z]{2,6}\b",
    re.DOTALL,
)
_PLACEHOLDER = re.compile(r"ZXQ(\d+)QXZ", re.IGNORECASE)


def protect(text: str) -> tuple[str, list[str]]:
    """Replace protected spans with placeholders. Returns (text, originals)."""
    originals: list[str] = []

    def _swap(match: re.Match) -> str:
        originals.append(match.group(0))
        return f"ZXQ{len(originals) - 1}QXZ"

    return _PATTERN.sub(_swap, text), originals


def restore(text: str, originals: list[str]) -> str | None:
    """Put the originals back. Returns None if the engine dropped or
    duplicated a placeholder, so the caller can fall back safely."""
    found = [int(m.group(1)) for m in _PLACEHOLDER.finditer(text)]
    if sorted(found) != list(range(len(originals))):
        return None
    return _PLACEHOLDER.sub(lambda m: originals[int(m.group(1))], text)
