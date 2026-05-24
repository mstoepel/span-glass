# span-glass

Turn OpenTelemetry spans from any agent framework into the evidence layer for
promptfoo evals — trajectory, tool use, and beyond.

One instrument call per framework and one shared normalization seam — no
per-framework bridge code.

## How it works

Every supported framework is instrumented with [OpenLLMetry](https://github.com/traceloop/openllmetry),
which emits OpenTelemetry GenAI (`gen_ai.*`) spans. A single span processor runs
an **adapter** that ensures the tool name lands under the key promptfoo reads
(`tool.name`). Because all frameworks share the `gen_ai.*` vocabulary, the
adapter is written once, not per framework.

```
framework  ->  OpenLLMetry instrumentor  ->  adapter (normalize)  ->  promptfoo OTLP receiver
                                                                        -> trajectory:* assertions
```

## Install

```bash
pip install span-glass[langchain]        # or [openai-agents], [crewai]
```

The base install pulls the OpenTelemetry SDK and OTLP exporter; the extras add
the matching OpenLLMetry instrumentor for your framework.

## Quick start

```python
from span_glass import core, instrument

core.configure(service_name="my-agent")   # defaults to GenAIAdapter
instrument.instrument_langchain()         # or instrument_openai_agents(), etc.
```

Then in your provider's `call_api`, wrap the agent run so spans correlate to the
test case:

```python
token = core.attach_traceparent(context.get("traceparent"))
try:
    result = agent.invoke(...)
finally:
    core.detach(token)
    core.flush()
```

See `examples/example_langchain_provider.py` for a complete provider.

## About the `gen_ai.tool.name` assumption

OpenLLMetry emits the tool name under `gen_ai.tool.name`. promptfoo's published
docs list `tool.name`, `function.name`, and `ai.toolCall.name` as the recognized
tool-name keys — `gen_ai.tool.name` is **not** documented, though promptfoo's
codebase is already `gen_ai.*`-aware and the docs may lag the code.

`GenAIAdapter` is written to be correct **either way**: it copies
`gen_ai.tool.name` to `tool.name` only when `tool.name` is absent. So:

- If promptfoo already reads `gen_ai.tool.name`, the copy is a no-op — zero-cost.
- If it doesn't, the copy makes `trajectory:tool-used` pass anyway.

You ship working code without needing the assumption to be true.

### One-time verification (optional, ~20 min)

To learn which branch is live, temporarily disable the adapter
(`core.configure(adapter=NoOpAdapter())`), run a one-tool eval with a
`trajectory:tool-used` assertion, and check the result:

- **passes** → promptfoo reads `gen_ai.tool.name` natively; you have a true
  zero-remap path and could drop the adapter.
- **fails** → the adapter's copy is doing real work; keep it.

Either result is fine — the adapter is safe to leave in place regardless.

## Swapping vocabularies

If you switch from OpenLLMetry to OpenInference instrumentation, pass a
different adapter; nothing else changes:

```python
from span_glass import OpenInferenceAdapter
core.configure(adapter=OpenInferenceAdapter())
```

## Frameworks without an instrumentor

For a framework neither OpenLLMetry nor OpenInference covers, write a native
bridge (a framework callback handler or tracing processor) that sets `tool.name`
/ `tool.arguments` directly and exports to `localhost:4318`. The adapter seam is
only needed when you're translating someone else's vocabulary; a hand-written
bridge can target promptfoo's keys from the start.

## Maintenance surface

The thing to test per release is that `tool.name` actually gets populated for
each supported framework against the OpenLLMetry versions you claim to support.
Keep a small fixture per framework (a known one-tool agent + a
`trajectory:tool-used` assertion). That suite is the real maintenance burden —
far smaller than maintaining N native bridges.
