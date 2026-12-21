import pytest

from leena_narang.content_translation import engine


class FakeTranslation:
    def __init__(self, fn):
        self.fn = fn

    def translate(self, text):
        return self.fn(text)


@pytest.fixture
def fake_engine(monkeypatch):
    def install(fn):
        monkeypatch.setattr(engine, "_get_translation", lambda src, dst: FakeTranslation(fn))

    return install


def test_unsupported_locale_returns_none():
    assert engine.translate_text("Hello", "de") is None


def test_empty_and_blank_text_are_returned_as_is(fake_engine):
    fake_engine(lambda t: 1 / 0)  # must never be called
    assert engine.translate_text("", "fr") == ""
    assert engine.translate_text("   ", "fr") == "   "


def test_protected_tokens_survive_translation(fake_engine):
    fake_engine(lambda t: t.replace("Revenue", "Revenus"))
    result = engine.translate_text("YoY Revenue KPI: {{ metric_name }}", "fr")
    assert result == "YoY Revenus KPI: {{ metric_name }}"


def test_engine_dropping_a_token_returns_none(fake_engine):
    fake_engine(lambda t: "Revenus")
    assert engine.translate_text("YoY Revenue KPI", "fr") is None


def test_engine_receives_protected_text_not_raw(fake_engine):
    seen = []
    fake_engine(lambda t: seen.append(t) or t)
    engine.translate_text("YoY Revenue KPI", "fr")
    assert "KPI" not in seen[0] and "YoY" not in seen[0]
