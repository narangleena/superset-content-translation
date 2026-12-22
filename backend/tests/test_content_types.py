from types import SimpleNamespace

from leena_narang.content_translation.content_types import field_for, source_text_for
from leena_narang.content_translation.hook import lookup_many
from leena_narang.content_translation.service import translate_with_cache


def test_dashboard_title_uses_dashboard_title_field():
    assert field_for("dashboard_title") == "dashboard_title"


def test_chart_title_uses_slice_name_field():
    assert field_for("chart_title") == "slice_name"


def test_unknown_or_invalid_type_is_unsupported():
    assert field_for("column_label") is None
    assert field_for(None) is None
    assert field_for(42) is None


def test_source_text_for_chart_reads_slice_name():
    chart = SimpleNamespace(slice_name="Gender")
    assert source_text_for("chart_title", chart) == "Gender"


def test_source_text_for_dashboard_reads_dashboard_title():
    dash = SimpleNamespace(dashboard_title="Sales")
    assert source_text_for("dashboard_title", dash) == "Sales"


def test_missing_text_becomes_empty_string():
    assert source_text_for("chart_title", SimpleNamespace(slice_name=None)) == ""
    assert source_text_for("chart_title", SimpleNamespace()) == ""


def test_unsupported_type_gives_empty_string():
    assert source_text_for("column_label", SimpleNamespace(slice_name="x")) == ""


def test_chart_and_dashboard_with_same_id_are_cached_separately(store):
    calls = []

    def fn(text, locale):
        calls.append(text)
        return "Genre"

    translate_with_cache(store, "dashboard_title", 1, "fr", "Gender", translate=fn)
    translate_with_cache(store, "chart_title", 1, "fr", "Gender", translate=fn)
    assert len(calls) == 2


def test_translated_chart_title_is_found_by_the_hook(store):
    translate_with_cache(
        store, "chart_title", 41, "fr", "Gender", translate=lambda t, l: "Genre"
    )
    assert lookup_many(store, ["Gender", "Unknown"], "fr") == {
        "Gender": "Genre",
        "Unknown": None,
    }
