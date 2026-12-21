from leena_narang.content_translation import translation_store as ts


def test_make_key():
    assert ts.make_key("dashboard_title", 12, "fr") == "dashboard_title:12:fr"


def test_source_hash_is_stable_and_distinct():
    assert ts.source_hash("Sales") == ts.source_hash("Sales")
    assert ts.source_hash("Sales") != ts.source_hash("Sale")


def test_miss_returns_none(store):
    assert store.get("dashboard_title", 12, "fr", "Sales by Region") is None


def test_put_then_get(store):
    store.put("dashboard_title", 12, "fr", "Sales by Region", "Ventes par région")
    assert store.get("dashboard_title", 12, "fr", "Sales by Region") == "Ventes par région"


def test_stale_entry_is_a_miss_when_source_changes(store):
    store.put("dashboard_title", 12, "fr", "Sales by Region", "Ventes par région")
    assert store.get("dashboard_title", 12, "fr", "Sales by Area") is None


def test_stored_record_contents(store, kv):
    store.put("dashboard_title", 12, "fr", "Sales", "Ventes")
    record = kv.d["dashboard_title:12:fr"]
    assert record["text"] == "Ventes"
    assert record["source_text"] == "Sales"
    assert record["source_hash"] == ts.source_hash("Sales")
    assert record["engine"] == "argos"
    assert "created_at" in record


def test_lookup_reads_from_the_shared_store(monkeypatch, store):
    store.put("dashboard_title", 12, "fr", "Sales", "Ventes")
    monkeypatch.setattr(ts, "get_shared_store", lambda: store)
    result = ts.lookup("Sales", "fr", content_type="dashboard_title", content_id=12)
    assert result == "Ventes"


def test_lookup_without_context_returns_none():
    assert ts.lookup("Sales", "fr") is None
