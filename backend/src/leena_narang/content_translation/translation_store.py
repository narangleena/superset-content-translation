"""Translation cache. Storage is injected so tests can use a dict."""
from __future__ import annotations
from contextlib import contextmanager

import hashlib
from datetime import datetime, timezone
from typing import Any, Protocol


class KeyValueStore(Protocol):
    def get(self, key: str) -> Any: ...
    def set(self, key: str, value: Any) -> Any: ...
    def remove(self, key: str) -> Any: ...


def source_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def make_key(content_type: str, content_id: str | int, locale: str) -> str:
    return f"{content_type}:{content_id}:{locale}"

def text_key(locale: str, source_text: str) -> str:
    return f"text:{source_hash(source_text)}:{locale}"

class TranslationStore:
    def __init__(self, kv: KeyValueStore) -> None:
        self._kv = kv

    def get(self, content_type, content_id, locale, source_text) -> str | None:
        """Cached translation, or None if missing or the source text changed."""
        record = self._kv.get(make_key(content_type, content_id, locale))
        if not record:
            return None
        if record.get("source_hash") != source_hash(source_text):
            return None  # stale: English title was edited
        return record["text"]

    def put(self, content_type, content_id, locale, source_text,
            translated_text, engine="argos") -> None:
        self._kv.set(
            make_key(content_type, content_id, locale),
            {
                "text": translated_text,
                "source_text": source_text,
                "source_hash": source_hash(source_text),
                "engine": engine,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )

    def get_by_text(self, locale, source_text) -> str | None:
        """Lookup by English text only (used by the SIP-161 hook)."""
        record = self._kv.get(text_key(locale, source_text))
        if not record or record.get("source_text") != source_text:
            return None
        return record["text"]

    def put_by_text(self, locale, source_text, translated_text,
                    engine="argos") -> None:
        self._kv.set(
            text_key(locale, source_text),
            {
                "text": translated_text,
                "source_text": source_text,
                "source_hash": source_hash(source_text),
                "engine": engine,
                "created_at": datetime.now(timezone.utc).isoformat(),
            },
        )


_context = None

def set_context(ctx) -> None:
    """Called once from entrypoint.py while Superset is loading the extension."""
    global _context
    _context = ctx


@contextmanager
def extension_scope():
    """Re-enter the extension context for the duration of a request.

    Superset's persistent storage reads the current extension from a
    ContextVar that is only set while loading, so request handlers must
    set it themselves. Workaround, see the project notes.
    """
    from superset.extensions.context import use_context

    if _context is None:
        raise RuntimeError("Extension context was not captured at load time")
    with use_context(_context):
        yield

def get_shared_store() -> TranslationStore:
    """Cache backed by Superset's shared (all-users) persistent storage.

    The context is captured at load time, because get_context() only works
    while the extension is loading, not inside a request.
    """
    if _context is None:
        raise RuntimeError("Extension context was not captured at load time")
    return TranslationStore(_context.storage.persistent.shared)

def lookup(default_text: str, locale: str, **context) -> str | None:
    """Cache lookup shaped like SIP-161's TRANSLATION_HOOK.

    Expects context to contain content_type and content_id. Returns the
    cached translation, or None on a miss (translation happens in step 3.5).
    """
    content_type = context.get("content_type")
    content_id = context.get("content_id")
    if content_type is None or content_id is None:
        return None
    return get_shared_store().get(content_type, content_id, locale, default_text)
