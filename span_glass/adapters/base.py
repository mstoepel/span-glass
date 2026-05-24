"""
adapters/base.py

The adapter seam. An adapter's only job is normalize(span): given a finished
OpenTelemetry span, ensure the tool-identifying attributes are present under the
keys promptfoo's normalizer reads (tool.name, tool.arguments). Everything
vocabulary-specific lives behind this contract, so core/ and the per-framework
shims never mention gen_ai.* or openinference.* directly.

Swap adapters by passing a different instance to core.configure(); nothing else
in the package changes.
"""

from abc import ABC, abstractmethod


# The keys promptfoo's normalizer is documented to recognize for tool steps.
# Centralized here so there is exactly one place to update if promptfoo adds
# or changes recognized keys.
PROMPTFOO_TOOL_NAME = "tool.name"
PROMPTFOO_TOOL_ARGS = "tool.arguments"
PROMPTFOO_TOOL_OUTPUT = "tool.output"


class Adapter(ABC):
    """Translate one instrumentation vocabulary into promptfoo's tool keys."""

    @abstractmethod
    def normalize(self, span) -> None:
        """Mutate the live span in place so promptfoo-recognized keys exist.

        Called from a SpanProcessor.on_end hook. Must be a no-op when the span
        already carries the promptfoo keys (idempotent), so it is safe to run
        even if the underlying instrumentation or promptfoo changes behavior.
        """
        raise NotImplementedError

    @staticmethod
    def _has(span, key) -> bool:
        attrs = span.attributes or {}
        value = attrs.get(key)
        return value is not None and value != ""
