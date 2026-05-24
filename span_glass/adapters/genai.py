"""
adapters/genai.py

Adapter for OpenLLMetry and any other OTel-GenAI-aligned instrumentation. These
emit tool data under the gen_ai.* namespace, with the tool name at
gen_ai.tool.name.

DESIGN NOTE — why this is "defensive" rather than an unconditional remap:

  As of the promptfoo docs current at build time, the recognized tool-name keys
  are tool.name, function.name, and ai.toolCall.name. gen_ai.tool.name is NOT
  documented as recognized. BUT promptfoo's codebase is already gen_ai.* aware
  (its built-in providers emit gen_ai.* for tokens/model), and the docs lag the
  code, so promptfoo MAY already read gen_ai.tool.name.

  This adapter is correct in BOTH worlds:
    - If promptfoo reads gen_ai.tool.name: tool.name is effectively satisfied
      upstream; our copy is a harmless no-op (we only copy when tool.name is
      absent). Zero-remap path.
    - If promptfoo does NOT read gen_ai.tool.name: our one-line copy populates
      tool.name and the assertion passes anyway.

  Either way you ship working code. The 20-minute receiver test only tells you
  WHICH branch is active — it is not a blocker.
"""

from .base import (
    Adapter,
    PROMPTFOO_TOOL_NAME,
    PROMPTFOO_TOOL_ARGS,
    PROMPTFOO_TOOL_OUTPUT,
)


class GenAIAdapter(Adapter):
    # OTel GenAI semantic-convention keys (experimental as of early 2026).
    GENAI_TOOL_NAME = "gen_ai.tool.name"
    # Argument/output keys are less settled in the spec; these are the common
    # shapes. Adjust if your OpenLLMetry version emits different ones — confirm
    # against the Trace Timeline.
    GENAI_TOOL_ARGS = "gen_ai.tool.call.arguments"
    GENAI_TOOL_OUTPUT = "gen_ai.tool.call.result"

    def normalize(self, span) -> None:
        attrs = span.attributes or {}

        # Only act on spans that actually carry a gen_ai tool name. Leaves LLM
        # and other spans untouched.
        genai_name = attrs.get(self.GENAI_TOOL_NAME)
        if not genai_name:
            return

        # Defensive: only set when promptfoo's key is missing. Idempotent.
        if not self._has(span, PROMPTFOO_TOOL_NAME):
            span.set_attribute(PROMPTFOO_TOOL_NAME, genai_name)

        args = attrs.get(self.GENAI_TOOL_ARGS)
        if args is not None and not self._has(span, PROMPTFOO_TOOL_ARGS):
            span.set_attribute(
                PROMPTFOO_TOOL_ARGS, args if isinstance(args, str) else str(args)
            )

        output = attrs.get(self.GENAI_TOOL_OUTPUT)
        if output is not None and not self._has(span, PROMPTFOO_TOOL_OUTPUT):
            span.set_attribute(
                PROMPTFOO_TOOL_OUTPUT, output if isinstance(output, str) else str(output)
            )
