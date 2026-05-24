"""
span_glass — get agent tool spans into promptfoo's trajectory:* assertions
across frameworks, using OpenLLMetry instrumentation by default.

Public API:
    from span_glass import core, instrument
    from span_glass.adapters.genai import GenAIAdapter
    from span_glass.adapters.openinference import OpenInferenceAdapter
"""

from . import core, instrument
from .adapters.base import Adapter
from .adapters.genai import GenAIAdapter
from .adapters.openinference import OpenInferenceAdapter

__all__ = [
    "core",
    "instrument",
    "Adapter",
    "GenAIAdapter",
    "OpenInferenceAdapter",
]
