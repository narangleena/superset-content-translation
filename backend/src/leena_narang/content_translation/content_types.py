"""Which kinds of text the extension can translate, and where the English lives.

Kept free of Superset imports so it can be unit tested on its own.
"""
from __future__ import annotations

from typing import Any

# content_type (as sent by the panel / API)  ->  attribute holding the English text
CONTENT_FIELDS: dict[str, str] = {
    "dashboard_title": "dashboard_title",
    "chart_title": "slice_name",
}


def field_for(content_type: Any) -> str | None:
    """Attribute name for a supported content type, or None if unsupported."""
    if not isinstance(content_type, str):
        return None
    return CONTENT_FIELDS.get(content_type)


def source_text_for(content_type: str, obj: Any) -> str:
    """The English text of `obj` for this content type ('' if it has none)."""
    field = field_for(content_type)
    if field is None:
        return ""
    return getattr(obj, field, None) or ""
