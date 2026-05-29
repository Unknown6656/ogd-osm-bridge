# Integration tests

These tests exercise the full stack against the WP-F golden fixtures:

```
Playwright -> osmpid-ui -> osmpid-service -> (mocked) osm_client -> fixtures
```

## Status

**Skeleton only.** The packages they depend on
(`osmpid-core`, `osmpid-service`, `osmpid-ui`) do not yet exist. The file
`test_end_to_end.py.skeleton` is intentionally named with a non-`.py`
suffix so `pytest` will **not** collect it. At **M3 (integration phase)**
the file will be renamed to `test_end_to_end.py` and activated.

## Activation checklist (do at M3)

1. Confirm `packages/osmpid-service` is importable and exposes a FastAPI
   `app` object.
2. Confirm `packages/osmpid-ui` builds with `pnpm build` and ships a
   `dist/` directory the test fixture can serve.
3. Install runtime extras::

       uv sync --all-extras
       uv run playwright install --with-deps chromium

4. Rename the skeleton:

   ```bash
   git mv tests/integration/test_end_to_end.py.skeleton \
          tests/integration/test_end_to_end.py
   ```

5. Add `tests/integration` to the workspace ``tool.pytest.ini_options
   .testpaths`` list in the root ``pyproject.toml``.
6. Run:

   ```bash
   uv run pytest tests/integration -v
   ```

## What the tests cover

- A `/validate` call for every `osm/*.json` fixture matches the
  `_meta.expected_status` and (where present) `_meta.expected_changed_reason`.
- A `/generate` call from raw OSM data produces a string that matches
  `_meta.expected_osmpid` byte-for-byte.
- Playwright drives the UI through one happy-path validate flow and one
  malformed-input flow per `ValidationStatus` value.

## Performance budget

Per WP-F acceptance criteria, the suite must complete in **< 60 s** in CI.
The skeleton uses a single shared service subprocess plus the browser
fixture's session scope to amortize startup cost across cases.
