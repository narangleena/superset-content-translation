"""Cache-first translation. Engine and store are injectable for tests."""
from __future__ import annotations

from typing import Callable

from .engine import translate_text
from .translation_store import TranslationStore


def translate_with_cache(
    store: TranslationStore,
    content_type: str,
    content_id: str | int,
    locale: str,
    source_text: str,
    translate: Callable[[str, str], str | None] = translate_text,
) -> tuple[str | None, bool]:
    """Returns (translated_text_or_None, from_cache)."""
    cached = store.get(content_type, content_id, locale, source_text)
    if cached is not None:
        if store.get_by_text(locale, source_text) is None:
            store.put_by_text(locale, source_text, cached)  # backfill
        return cached, True
    translated = translate(source_text, locale)
    if translated is None:
        return None, False  # unsupported locale or engine dropped a token
    store.put(content_type, content_id, locale, source_text, translated)
    store.put_by_text(locale, source_text, translated)
    return translated, False
