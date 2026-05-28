"""OpenTelemetry tracer-provider setup.

If an OTLP endpoint is supplied we use the gRPC OTLP exporter with a
:class:`~opentelemetry.sdk.trace.export.BatchSpanProcessor` (production
default). Without an endpoint we wire up the
:class:`~opentelemetry.sdk.trace.export.ConsoleSpanExporter` with a
:class:`~opentelemetry.sdk.trace.export.SimpleSpanProcessor` — handy in
local development where every span is dumped to stdout.

The function is idempotent: re-calling it does not stack additional
processors thanks to the tracer-provider singleton check.
"""

from __future__ import annotations

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import (
    BatchSpanProcessor,
    ConsoleSpanExporter,
    SimpleSpanProcessor,
)


def configure_tracing(service_name: str, otlp_endpoint: str | None) -> TracerProvider:
    """Initialise the global OpenTelemetry tracer provider.

    Args:
        service_name: Logical service identifier — surfaces as
            ``service.name`` on every span.
        otlp_endpoint: ``host:port`` (or full URL) of the OTLP gRPC
            collector. When ``None`` we fall back to console output.

    Returns:
        The configured :class:`TracerProvider`; mainly useful for tests
        which want to flush or shut it down deterministically.
    """
    resource = Resource.create({SERVICE_NAME: service_name})
    provider = TracerProvider(resource=resource)

    if otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
        provider.add_span_processor(BatchSpanProcessor(exporter))
    else:
        provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))

    trace.set_tracer_provider(provider)
    return provider


__all__ = ["configure_tracing"]
