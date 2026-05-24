"""
core.py

Owns everything vocabulary-agnostic:
  - the OTLP exporter pointed at promptfoo's receiver
  - a SpanProcessor that runs the chosen adapter on each finished span
  - per-call traceparent attachment so spans correlate to the right eval row

The per-framework shims call configure() once, then instrument(). Nothing here
knows about gen_ai.* vs openinference.* — that lives entirely in the adapter.
"""

from opentelemetry import trace, context as otel_context
from opentelemetry.propagate import extract
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

from .adapters.base import Adapter
from .adapters.genai import GenAIAdapter

_PROMPTFOO_OTLP = "http://localhost:4318/v1/traces"

# Module-level handles set by configure().
_provider = None
_adapter: Adapter = None


class _AdapterSpanProcessor(SpanProcessor):
    """Runs the active adapter's normalize() as each span finishes, BEFORE the
    export processor ships it. Registration order in configure() guarantees
    this fires first."""

    def __init__(self, adapter: Adapter):
        self._adapter = adapter

    def on_start(self, span, parent_context=None):
        pass

    def on_end(self, span):
        try:
            self._adapter.normalize(span)
        except Exception:
            # Never let a normalization bug drop the span; export it raw so it
            # is at least visible in the Trace Timeline for debugging.
            pass

    def shutdown(self):
        pass

    def force_flush(self, timeout_millis=30000):
        return True


def configure(adapter: Adapter = None, service_name: str = "span-glass"):
    """Set up the tracer provider, adapter, and exporters. Call once at import
    time of your provider module. Defaults to GenAIAdapter (OpenLLMetry)."""
    global _provider, _adapter
    _adapter = adapter or GenAIAdapter()

    _provider = TracerProvider(resource=Resource.create({"service.name": service_name}))
    # Order matters: adapter (remap) first, exporter second.
    _provider.add_span_processor(_AdapterSpanProcessor(_adapter))
    _provider.add_span_processor(
        SimpleSpanProcessor(OTLPSpanExporter(endpoint=_PROMPTFOO_OTLP))
    )
    trace.set_tracer_provider(_provider)
    return _provider


def attach_traceparent(traceparent):
    """Attach promptfoo's per-test trace context so spans created during the
    agent run parent to the right eval row. Returns a token; pass it to
    detach() in a finally block. Use around your agent invocation."""
    if not traceparent:
        return None
    ctx = extract({"traceparent": traceparent})
    return otel_context.attach(ctx)


def detach(token):
    if token is not None:
        otel_context.detach(token)


def flush():
    if _provider is not None:
        _provider.force_flush()
