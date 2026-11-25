"""
Oyantra Framework Adapters (v6.2.2).
First-class drop-in bindings for LangChain, CrewAI, OpenClaw, AutoGen, and custom LLM agent pipelines.
"""

from oyantra.adapters.langchain import OyantraChatMessageHistory, OyantraRetriever
from oyantra.adapters.crewai import OyantraCrewMemory
from oyantra.adapters.openclaw import (
    session_start_hook,
    pre_compact_hook,
    post_compact_hook,
    session_end_hook,
)

__all__ = [
    "OyantraChatMessageHistory",
    "OyantraRetriever",
    "OyantraCrewMemory",
    "session_start_hook",
    "pre_compact_hook",
    "post_compact_hook",
    "session_end_hook",
]
