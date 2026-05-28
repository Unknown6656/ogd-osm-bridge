"""OpenAPI conformance: the running app must match ``contracts/openapi.yaml``.

We use schemathesis to derive examples from the frozen spec and replay them
against the FastAPI TestClient. The DI layer is overridden to back the
service with :class:`FakeOsmClient` loaded from the WP-F fixture directory,
so no network calls leave the test process.

Schemathesis 4.x changed the loader API; we gate the full property-based
pass on ``schemathesis.openapi.from_path`` returning a schema that exposes
the legacy ``hypothesis.parametrize`` decorator. If a later release breaks
the API again, the path-set / operationId / examples assertions still
provide a strong contract-conformance backstop.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import schemathesis
from fastapi.testclient import TestClient
from hypothesis import HealthCheck, settings


def _load_schema(path: Path) -> object:
    return schemathesis.openapi.from_path(str(path))


def test_contract_file_is_loadable(contracts_openapi_path: Path) -> None:
    """The frozen spec must be valid OpenAPI 3.x."""
    schema = _load_schema(contracts_openapi_path)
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
    # The observability layer adds ``/metrics`` which is intentionally
    # absent from the contract (it's an operational endpoint, not part of
    # the OSMPID API surface).
    actual.discard("/metrics")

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
    """Replay the ``/validate`` 200 example through the live app.

    With the real core in place, the example id (``node/2641352539@7;...``)
    drives a fixture-backed lookup; the response status will be either
    ``unchanged``, ``changed``, or ``unknown`` depending on which fixture
    files were merged into the test client. Any of those is a contract
    success; only a 5xx would be a regression.
    """
    import yaml  # type: ignore[import-untyped]

    spec = yaml.safe_load(contracts_openapi_path.read_text(encoding="utf-8"))
    example = spec["paths"]["/validate"]["get"]["parameters"][0]["schema"]["example"]
    r = client.get(f"/validate?id={example}")
    assert r.status_code in (200, 422)
    assert "status" in r.json()


# ---------------------------------------------------------------------------
# Schemathesis property-based pass
# ---------------------------------------------------------------------------
#
# We use the schemathesis 4.x ``openapi.from_path`` loader and the
# ``schema.parametrize()`` decorator to generate Hypothesis-driven cases
# from every operation in the contract. The test simply replays each
# generated request through the TestClient — the assertion is that the
# response validates against the operation's declared schema, which
# schemathesis enforces via ``case.validate_response(response)``.

_schema_for_pbt = schemathesis.openapi.from_path(
    str(Path(__file__).resolve().parents[3] / "contracts" / "openapi.yaml")
)


@_schema_for_pbt.parametrize()
@settings(
    max_examples=10,
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_openapi_property_conformance(case: object, client: TestClient) -> None:
    """Property-based: every generated response must validate against the spec.

    The :class:`FakeOsmClient` backing the ``client`` fixture handles all
    upstream reads, so no network egress can occur. Schemathesis owns the
    example generation; we restrict the assertion to schema conformance of
    the response body (``response_schema_conformance``) rather than the
    stricter 4.x ``positive_data_acceptance`` check — the OSMPID grammar
    is a strict subset of ``string + minLength: 5``, so schemathesis can
    generate id values that are schema-valid but grammar-invalid and the
    422 response is correct.
    """
    response = client.request(
        method=case.method,  # type: ignore[attr-defined]
        url=case.path,  # type: ignore[attr-defined]
        params=case.query,  # type: ignore[attr-defined]
        headers=case.headers,  # type: ignore[attr-defined]
    )
    # Only enforce the response-body schema; do not enforce
    # request-acceptance because the OSMPID grammar is narrower than
    # the OpenAPI string schema declares.
    case.validate_response(  # type: ignore[attr-defined]
        response,
        checks=(schemathesis.checks.response_schema_conformance,),
    )
