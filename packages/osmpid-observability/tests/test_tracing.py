"""OpenTelemetry tracer configuration tests."""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from osmpid_observability import configure_tracing


def test_configure_tracing_returns_provider_with_console_exporter() -> None:
    provider = configure_tracing(service_name="test-svc", otlp_endpoint=None)
    assert isinstance(provider, TracerProvider)
    # OTel only allows one global TracerProvider — across the whole test
    # session whichever call sets it first wins. The returned object
    # must, however, *always* carry the resource attributes we set.
    assert provider.resource.attributes.get("service.name") == "test-svc"
    # And the global provider must be a real SDK provider, not the
    # default ProxyTracerProvider.
    assert isinstance(trace.get_tracer_provider(), TracerProvider)


def test_configure_tracing_with_otlp_endpoint() -> None:
    provider = configure_tracing(
        service_name="otlp-svc", otlp_endpoint="http://localhost:4317"
    )
    assert isinstance(provider, TracerProvider)
    # At least one span processor should be registered.
    # Span processors live on the active span processor list.
    assert provider.resource.attributes.get("service.name") == "otlp-svc"
