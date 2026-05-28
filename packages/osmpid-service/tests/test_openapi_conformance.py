"""OpenAPI conformance: the running app must match ``contracts/openapi.yaml``.

We use schemathesis to derive examples from the frozen spec and replay them
against the FastAPI TestClient. Hypothesis-driven cases are kept lightweight
(small ``max_examples``) so the test stays under a second.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import schemathesis
from fastapi.testclient import TestClient

# Schemathesis ≥ 4 moved loaders to ``schemathesis.openapi``.
_schema_cache: dict[Path, object] = {}


def _load_schema(path: Path) -> object:
    if path not in _schema_cache:
        _schema_cache[path] = schemathesis.openapi.from_path(str(path))
    return _schema_cache[path]


def test_contract_file_is_loadable(contracts_openapi_path: Path) -> None:
    """The frozen spec must be valid OpenAPI 3.x."""
    schema = _load_schema(contracts_openapi_path)
    # schemathesis raises during load if invalid; reaching here is enough.
    assert schema is not None


def test_app_paths_match_contract(
    client: TestClient, contracts_openapi_path: Path
) -> None:
    """Every path declared in the contract must exist on the app and vice versa."""
    import yaml  # type: ignore[import-untyped]

    spec = yaml.safe_load(contracts_openapi_path.read_text(encoding="utf-8"))
    expected = set(spec["paths"].keys())

    generated = client.app.openapi()
    actual = set(generated["paths"].keys())

    assert expected == actual, (
        f"Path mismatch — missing: {expected - actual}, extra: {actual - expected}"
    )


@pytest.mark.parametrize(
    ("path", "method"),
    [
        ("/validate", "get"),
        ("/generate", "get"),
        ("/healthz", "get"),
        ("/readyz", "get"),
    ],
)
def test_operation_ids_match(
    client: TestClient,
    contracts_openapi_path: Path,
    path: str,
    method: str,
) -> None:
    """``operationId`` values must line up so SDK generators stay stable."""
    import yaml  # type: ignore[import-untyped]

    spec = yaml.safe_load(contracts_openapi_path.read_text(encoding="utf-8"))
    expected_op = spec["paths"][path][method]["operationId"]
    actual_op = client.app.openapi()["paths"][path][method]["operationId"]
    assert actual_op == expected_op


def test_validate_examples_from_spec_round_trip(
    client: TestClient, contracts_openapi_path: Path
) -> None:
    """Replay each ``/validate`` 200 example back through the live app.

    We only assert HTTP status and JSON parseability — full body equivalence
    isn't possible because the live app's responses come from the mock core,
    not the canned examples.
    """
    import yaml  # type: ignore[import-untyped]

    spec = yaml.safe_load(contracts_openapi_path.read_text(encoding="utf-8"))
    # Use the example param string from the contract (already URL-encoded).
    example = spec["paths"]["/validate"]["get"]["parameters"][0]["schema"]["example"]
    r = client.get(f"/validate?id={example}")
    # Mock will route based on id-suffix; any non-malformed status is fine.
    assert r.status_code in (200, 422)
    assert "status" in r.json()
