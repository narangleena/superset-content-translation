from leena_narang.content_translation.hook import lookup_many


def test_text_cache_roundtrip(store):
    store.put_by_text("fr", "Sales Dashboard", "Tableau de bord des ventes")
    assert store.get_by_text("fr", "Sales Dashboard") == "Tableau de bord des ventes"


def test_text_cache_miss_and_wrong_locale(store):
    store.put_by_text("fr", "Sales Dashboard", "X")
    assert store.get_by_text("fr", "Other") is None
    assert store.get_by_text("de", "Sales Dashboard") is None


def test_lookup_many_returns_none_for_misses(store):
    store.put_by_text("fr", "A", "a-fr")
    assert lookup_many(store, ["A", "B"], "fr") == {"A": "a-fr", "B": None}


def test_service_fills_text_cache(store):
    from leena_narang.content_translation.service import translate_with_cache
    translate_with_cache(store, "dashboard_title", 1, "fr", "Hello",
                         translate=lambda t, l: "Bonjour")
    assert store.get_by_text("fr", "Hello") == "Bonjour"


def test_service_backfills_text_cache_on_hit(store):
    from leena_narang.content_translation.service import translate_with_cache
    store.put("dashboard_title", 1, "fr", "Hello", "Bonjour")
    text, from_cache = translate_with_cache(store, "dashboard_title", 1, "fr", "Hello")
    assert (text, from_cache) == ("Bonjour", True)
    assert store.get_by_text("fr", "Hello") == "Bonjour"
