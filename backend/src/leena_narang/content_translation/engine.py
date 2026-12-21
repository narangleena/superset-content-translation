"""Argos Translate wrapper with acronym/Jinja protection."""
from __future__ import annotations

import logging

from .protect import protect, restore

logger = logging.getLogger(__name__)

SUPPORTED_LOCALES = {"fr"}
SOURCE_LOCALE = "en"
_ready: set[tuple[str, str]] = set()


def _get_translation(src: str, dst: str):
    # Imported lazily: argostranslate pulls in torch and is slow to import.
    import argostranslate.package as pkg
    import argostranslate.translate as tr

    if (src, dst) not in _ready:
        if tr.get_translation_from_codes(src, dst) is None:
            logger.info("Downloading Argos model %s->%s", src, dst)
            pkg.update_package_index()
            model = next(
                p for p in pkg.get_available_packages()
                if p.from_code == src and p.to_code == dst
            )
            pkg.install_from_path(model.download())
        _ready.add((src, dst))
    return tr.get_translation_from_codes(src, dst)


def translate_text(text: str, locale: str) -> str | None:
    """English -> locale. Returns None if the text could not be translated
    safely (unsupported locale, or the engine dropped a protected token)."""
    if locale not in SUPPORTED_LOCALES:
        return None
    if not text or not text.strip():
        return text
    protected, originals = protect(text)
    translated = _get_translation(SOURCE_LOCALE, locale).translate(protected)
    restored = restore(translated, originals)
    if restored is None:
        logger.warning("Engine dropped a protected token for %r", text)
    return restored
