# OGD-OSM Bridge

A Python library and FastAPI service implementing **OSM Persistent IDs** (OSMPID) — stable references to OpenStreetMap elements that persist across edits.

Built as a [Govtech Hacking Challenge](https://govtech.digisus-lab.ch/project/44) project at the Swiss Govtech Hackathon 2026.

## Project Structure

```
├── osmpid/              # Python package (src layout)
│   └── src/osmpid/
│       ├── models.py      # Core data types: OSMPermanentID, OSMElementData, OSMElementType
│       ├── parser.py       # Parse/serialize OSMPID strings
│       ├── generator.py    # Generate OSMPIDs from live OSM data
│       ├── validator.py    # Validate OSMPIDs against current OSM state
│       ├── api_client.py   # OSM API 0.6 client with rate-limiting and retries
│       ├── recursion.py    # Recursive timestamp computation across child elements
│       └── exceptions.py   # Custom exception hierarchy
├── api/
│   └── main.py            # FastAPI service exposing /validate endpoint
├── tests/                 # pytest test suite (mocks OSM API with responses library)
└── SPECS.md               # Full OSMPID specification
```

## OSMPID Format

```
element_type/osm_id@version[;ISO8601_timestamp][?tag_list]
```

Examples:
- `node/2641352539@7`
- `way/99887766@12;2026-03-10T08:00:00Z?amenity`

The timestamp tracks the latest child element modification, allowing detection of changes even when the parent version stays the same.

## Development

- **Python 3.10+** with a `.venv` already set up
- **Package:** `cd osmpid && pip install -e .[test,dev]`
- **Tests:** `pytest` (run from project root or `osmpid/`)
- **Lint:** `ruff check` / `ruff format`
- **Type-check:** `mypy src/osmpid`
- **API server:** `uvicorn api.main:app --reload` (requires `osmpid[api]`)

## Key Concepts

- **Validation** compares stored version, child timestamps, and optional tags against live OSM data
- **Recursion** computes the latest timestamp across all child elements (nodes for ways, members for relations), with cycle protection
- **Change detection** distinguishes three causes: version changed, child changed, tag changed
- The OSM API client handles rate-limiting (1 req/s default), retries with exponential backoff, and proper user-agent identification

## Conventions

- Frozen dataclasses for immutable domain models
- No comments unless the why is non-obvious
- Tests use the `responses` library to mock OSM API calls
- Variable names drop the `element_` prefix where context is clear
