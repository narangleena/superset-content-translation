import sys
from pathlib import Path

import pytest

# Make the extension package importable without installing it.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from leena_narang.content_translation.translation_store import TranslationStore  # noqa: E402


class FakeKV:
    """In-memory stand-in for ctx.storage.persistent.shared."""

    def __init__(self):
        self.d = {}

    def get(self, key):
        return self.d.get(key)

    def set(self, key, value, options=None):
        self.d[key] = value

    def remove(self, key):
        self.d.pop(key, None)


@pytest.fixture
def kv():
    return FakeKV()


@pytest.fixture
def store(kv):
    return TranslationStore(kv)
