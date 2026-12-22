# Content Translation (Apache Superset extension)

Translate the text on your Apache Superset dashboards, such as dashboard and chart titles, into another language, using the asset translation hook introduced by [SIP-161](https://github.com/apache/superset/issues/32854).

> Status: early (v0.1.0), built as a learning project and as a reference for the SIP-161 hook. It was developed against Superset `master` at commit `7046dacbab`. Feedback is welcome.

![Video Game Sales dashboard in French](docs/video-game-sales-fr.png)

*The dashboard title and chart panel titles in French. The three panels at the top keep a custom title typed on the dashboard, which Superset shows as typed (see Limitations).*

## What it does

Superset's SIP-161 lets you plug a function into `TRANSLATION_BATCH_HOOK` that returns a translation for each piece of dashboard text. This extension supplies that function and the tooling around it:

- **A cache-only batch hook** (`hook.py`). On every page load the hook only looks translations up in a local store. It never calls the translation engine while a dashboard renders, so pages stay fast. If a lookup fails, it returns nothing for that text and Superset falls back to the original English.
- **A translation engine** (`engine.py`) that uses [Argos Translate](https://github.com/argosopentech/argos-translate) (offline, open source) for English to French. Acronyms and Jinja placeholders are protected before translating and restored afterwards. If the engine drops a placeholder, the translation is rejected rather than saved.
- **A REST endpoint** (`api.py`) at `/api/v1/content_translation_api/translate` that translates a dashboard title and stores the result. It applies Superset's normal access checks, so a user can only translate dashboards they can see.
- **A translation cache** (`translation_store.py`) kept in Superset's shared extension storage. Entries are stored per asset (so a changed English title is detected and re-translated) and also by exact English text, which is what the hook looks up.
- **A small UI panel** (`frontend/src/TranslationPanel.tsx`) in a SQL Lab tab. It lists dashboards and charts and translates their titles to French one at a time or all at once, showing whether each result came from the cache.
- **Tests** under `backend/tests` (hook, engine, protection of placeholders, store, service).

Because the hook matches on exact English text, any text that Superset sends through the hook is translated as soon as a matching entry exists in the cache.

## Requirements

- A Superset build that includes SIP-161 ([#40679](https://github.com/apache/superset/pull/40679)) and the extensions framework
- Python 3.12 and Node (see Superset's `.nvmrc`)
- `argostranslate` in the same Python environment as Superset
- `ENABLE_I18N_ASSET_TRANSLATIONS` turned on, and more than one language in `LANGUAGES`

## Build

```bash
cd content-translation
superset-extensions build      # produces dist/
```

## Configure Superset

In `superset_config.py`:

```python
import logging

FEATURE_FLAGS = {
    "ENABLE_EXTENSIONS": True,
    "ENABLE_I18N_ASSET_TRANSLATIONS": True,
}

# Path to this repository (the folder that contains extension.json)
LOCAL_EXTENSIONS = ["/path/to/content-translation"]

# SIP-161 needs more than one language configured.
LANGUAGES = {
    "en": {"flag": "us", "name": "English"},
    "fr": {"flag": "fr", "name": "French"},
}


def TRANSLATION_BATCH_HOOK(default_texts, locale, **kwargs):
    # Lazy import: the extension is only importable after Superset loads it.
    try:
        from leena_narang.content_translation.hook import translation_batch_hook
    except ImportError as ex:
        logging.getLogger(__name__).warning("Translation hook import failed: %s", ex)
        return {}
    return translation_batch_hook(default_texts, locale, **kwargs)
```

Then run `superset db upgrade` and `superset init`, restart Superset, and check the log for "Loaded 1 extension(s) at startup".

## Usage

1. Translate a dashboard title through the panel, or call the endpoint (the first call downloads the Argos French model, which can take a while):

   ```
   POST /api/v1/content_translation_api/translate
   {"content_type": "dashboard_title", "content_id": 9, "locale": "fr"}
   # or, for a chart:
   {"content_type": "chart_title", "content_id": 41, "locale": "fr"}
   ```

2. Switch the interface language to French. The dashboard title now comes from the translation cache.

## Run the tests

```bash
cd backend
pytest
```

## Limitations (known, and on the roadmap)

- **Panel titles overridden on a dashboard are not translated.** If a chart's title was changed on a dashboard, Superset treats it as that dashboard's own text and shows it as typed (core only localizes a title equal to the chart name). To translate such a panel, remove the override so it shows the chart name.
- **Dashboard tab names and Markdown text boxes are not translated.**
- **Machine translation quality varies.** Short titles can come out literally wrong (for example "Sunburst"), so review the French before showing it to users.
- **French only** for now (`SUPPORTED_LOCALES = {"fr"}` in `engine.py`).
- **Table column headers, metric labels and axis labels are not translated.** The SIP-161 hook does not cover them yet. I proposed this upstream in [Discussion #47398](https://github.com/apache/superset/discussions/47398), and the maintainers agreed on a design.
- **Cache entries match on exact text.** If a title is edited, it needs translating again.
- **Language switch can show stale text in the same browser.** After switching language, a dashboard you already opened may still show the old language until you do a hard refresh with the cache disabled, or use a private window. I traced this to the dashboard detail response's `ETag` not varying with the viewer's locale; this is an upstream issue, not specific to this extension. <!-- TODO: link the upstream issue once filed -->
- This extension has no support for stored (per-asset) translations, the alternative approach in [SIP-201](https://github.com/apache/superset/issues/37790).

## Related

- SIP-161 parent issue: [#32854](https://github.com/apache/superset/issues/32854)
- SIP-161 follow-ups tracking issue: [#46652](https://github.com/apache/superset/issues/46652)
- Column header proposal: [Discussion #47398](https://github.com/apache/superset/discussions/47398)

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Author

Leena Narang
