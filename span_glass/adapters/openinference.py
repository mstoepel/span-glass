"""
adapters/openinference.py

Adapter for OpenInference (Arize) instrumentation, kept as a swappable
alternative to GenAIAdapter. OpenInference flattens tool data under
message.tool_calls.0.tool_call.function.* and tags the span kind TOOL.

You'd select this adapter instead of GenAIAdapter if you standardize on
OpenInference packages (broadest framework roster, Phoenix-native) rather than
OpenLLMetry. core/ and the shims are identical either way — only the instance
passed to configure() changes.
"""

from .base import (
    Adapter,
    PROMPTFOO_TOOL_NAME,
    PROMPTFOO_TOOL_ARGS,
)


class OpenInferenceAdapter(Adapter):
    OI_KIND = "openinference.span.kind"
    OI_NAME = "message.tool_calls.0.tool_call.function.name"
    OI_ARGS = "message.tool_calls.0.tool_call.function.arguments"
    OI_INPUT = "input.value"

    def normalize(self, span) -> None:
        attrs = span.attributes or {}
        if attrs.get(self.OI_KIND) != "TOOL":
            return

        name = attrs.get(self.OI_NAME)
        if name and not self._has(span, PROMPTFOO_TOOL_NAME):
            span.set_attribute(PROMPTFOO_TOOL_NAME, name)

        args = attrs.get(self.OI_ARGS) or attrs.get(self.OI_INPUT)
        if args and not self._has(span, PROMPTFOO_TOOL_ARGS):
            span.set_attribute(
                PROMPTFOO_TOOL_ARGS, args if isinstance(args, str) else str(args)
            )
