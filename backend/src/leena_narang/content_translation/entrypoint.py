from superset_core.extensions.context import get_context

from .translation_store import set_context

set_context(get_context())  # works here: this runs during extension loading

from .api import ContentTranslationAPI  # noqa: E402,F401

print("Content Translation extension registered")
