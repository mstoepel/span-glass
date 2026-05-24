"""
example_langchain_provider.py

A promptfoo Python provider using the span_glass package. Note how little
is here: one instrument call, and traceparent attach/detach around invoke().
No span code, no attribute mapping — the package handles all of it.

  pip install span-glass langchain langchain-openai \
    opentelemetry-instrumentation-langchain
  export OPENAI_API_KEY=...
  promptfoo eval -c promptfooconfig.yaml --no-cache
"""

from span_glass import core, instrument

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI

# Configure once (defaults to GenAIAdapter / OpenLLMetry) and instrument.
core.configure(service_name="support-agent")
instrument.instrument_langchain()


@tool
def search_orders(order_id: str) -> dict:
    """Look up an order by its ID and return status and carrier."""
    return {"order_id": order_id, "status": "shipped", "carrier": "UPS"}


@tool
def compose_reply(status: str) -> dict:
    """Compose a customer reply describing the order status."""
    return {"text": f"Your order has {status}. Anything else?"}


_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", "Look up the order, then compose a reply about its status."),
        ("human", "{input}"),
        ("placeholder", "{agent_scratchpad}"),
    ]
)
_llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
_agent = create_tool_calling_agent(_llm, [search_orders, compose_reply], _prompt)
_executor = AgentExecutor(agent=_agent, tools=[search_orders, compose_reply])


def call_api(prompt, options, context):
    traceparent = context.get("traceparent") if context else None
    token = core.attach_traceparent(traceparent)
    try:
        result = _executor.invoke({"input": prompt})
        return {"output": result.get("output", "")}
    finally:
        core.detach(token)
        core.flush()
