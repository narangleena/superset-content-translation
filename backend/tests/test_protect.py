from leena_narang.content_translation.protect import protect, restore


def test_known_acronyms_are_protected():
    text, originals = protect("YoY Revenue KPI")
    assert originals == ["YoY", "KPI"]
    assert "YoY" not in text and "KPI" not in text


def test_jinja_variable_is_protected():
    text, originals = protect("Total {{ metric_name }} by Region")
    assert originals == ["{{ metric_name }}"]
    assert "{{" not in text


def test_jinja_block_tags_are_protected():
    _, originals = protect("{% if x %}Sales{% endif %}")
    assert originals == ["{% if x %}", "{% endif %}"]


def test_all_caps_words_are_protected():
    _, originals = protect("USA Sales")
    assert originals == ["USA"]


def test_plain_text_is_unchanged():
    assert protect("Sales by Region") == ("Sales by Region", [])


def test_roundtrip_restores_original():
    src = "YoY Revenue KPI: {{ metric_name }} by Region"
    protected, originals = protect(src)
    assert restore(protected, originals) == src


def test_restore_handles_reordering_and_lowercase_tokens():
    assert restore("zxq1qxz et ZXQ0QXZ", ["YoY", "KPI"]) == "KPI et YoY"


def test_restore_returns_none_when_a_token_is_dropped():
    assert restore("ZXQ0QXZ seulement", ["YoY", "KPI"]) is None


def test_restore_returns_none_when_a_token_is_duplicated():
    assert restore("ZXQ0QXZ ZXQ0QXZ", ["YoY"]) is None
