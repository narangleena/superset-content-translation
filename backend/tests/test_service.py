from leena_narang.content_translation.service import translate_with_cache


def fake_translate(result="Ventes par région"):
    calls = []

    def fn(text, locale):
        calls.append((text, locale))
        return result

    return fn, calls


def test_miss_translates_and_caches(store):
    fn, calls = fake_translate()
    text, cached = translate_with_cache(
        store, "dashboard_title", 1, "fr", "Sales by Region", translate=fn
    )
    assert (text, cached) == ("Ventes par région", False)
    assert calls == [("Sales by Region", "fr")]
    assert store.get("dashboard_title", 1, "fr", "Sales by Region") == "Ventes par région"


def test_second_call_hits_cache_without_translating(store):
    fn, calls = fake_translate()
    translate_with_cache(store, "dashboard_title", 1, "fr", "Sales by Region", translate=fn)
    text, cached = translate_with_cache(
        store, "dashboard_title", 1, "fr", "Sales by Region", translate=fn
    )
    assert (text, cached) == ("Ventes par région", True)
    assert len(calls) == 1


def test_failed_translation_is_not_cached(store):
    fn, _ = fake_translate(result=None)
    text, cached = translate_with_cache(
        store, "dashboard_title", 1, "fr", "Sales by Region", translate=fn
    )
    assert (text, cached) == (None, False)
    assert store.get("dashboard_title", 1, "fr", "Sales by Region") is None


def test_changed_source_is_retranslated(store):
    fn, calls = fake_translate()
    translate_with_cache(store, "dashboard_title", 1, "fr", "Sales by Region", translate=fn)
    translate_with_cache(store, "dashboard_title", 1, "fr", "Sales by Area", translate=fn)
    assert len(calls) == 2


def test_different_dashboards_are_cached_separately(store):
    fn, calls = fake_translate()
    translate_with_cache(store, "dashboard_title", 1, "fr", "Sales", translate=fn)
    translate_with_cache(store, "dashboard_title", 2, "fr", "Sales", translate=fn)
    assert len(calls) == 2
