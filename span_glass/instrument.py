"""
instrument.py

Thin per-framework shims. Each is one OpenLLMetry instrumentor installed
against the shared tracer provider from core.configure(). They are deliberately
trivial — all the real work is in core/ and the adapter.

OpenLLMetry ships individual instrumentation packages; install only the ones
for frameworks you use. Imports are done lazily inside each function so a
missing package only errors when that specific shim is called.

  pip install opentelemetry-instrumentation-langchain
  pip install opentelemetry-instrumentation-openai-agents   # or -v2, per version
  pip install opentelemetry-instrumentation-crewai
"""

from . import core


def _ensure_configured():
    if core._provider is None:
        core.configure()


def instrument_langchain():
    _ensure_configured()
    from opentelemetry.instrumentation.langchain import LangChainInstrumentor

    LangChainInstrumentor().instrument(tracer_provider=core._provider)


def instrument_openai_agents():
    _ensure_configured()
    # Package name has varied across versions (…-openai-agents / …-v2). Import
    # whichever your environment provides.
    try:
        from opentelemetry.instrumentation.openai_agents import OpenAIAgentsInstrumentor
    except ImportError:
        from opentelemetry.instrumentation.openai_agents_v2 import (
            OpenAIAgentsInstrumentor,
        )

    OpenAIAgentsInstrumentor().instrument(tracer_provider=core._provider)


def instrument_crewai():
    _ensure_configured()
    from opentelemetry.instrumentation.crewai import CrewAIInstrumentor

    CrewAIInstrumentor().instrument(tracer_provider=core._provider)
