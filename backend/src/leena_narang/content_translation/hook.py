"""SIP-161 batch hook: cache-only, never calls the translation engine."""
from __future__ import annotations

import logging
from typing import Iterable, Mapping

from .translation_store import (
    TranslationStore,
    extension_scope,
    get_shared_store,
)

logger = logging.getLogger(__name__)


def lookup_many(
    store: TranslationStore, default_texts: Iterable[str], locale: str
) -> dict[str, str | None]:
    result: dict[str, str | None] = {}
    for text in default_texts:
        try:
            result[text] = store.get_by_text(locale, text)
        except Exception:  # a bad cache entry must never break a page
            result[text] = None
    return result


def translation_batch_hook(
    default_texts: Iterable[str], locale: str, **kwargs
) -> Mapping[str, str | None]:
    texts = list(default_texts)
    try:
        with extension_scope():
            return lookup_many(get_shared_store(), texts, locale)
    except Exception as ex:
        logger.warning("Content Translation hook failed: %s", ex)
        return {t: None for t in texts}
