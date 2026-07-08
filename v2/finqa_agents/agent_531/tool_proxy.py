from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin re-export layer that exposes the exact same smolagents tool objects
already declared in *agent.py* so that *agent_runner.py* can import them
without duplicating code.

Doing this guarantees that:
1. There is a single authoritative definition of every tool wrapper.
2. The JSON schema inferred by *smolagents* (via the @_make_tool decorator)
   remains consistent across the project.
"""

# Simply import the pre-wrapped tool objects from *agent.py*
from agent import TOOLS as _AGENT_TOOLS  # noqa: F401  (imported for re-export)

# Public symbol consumed by `agent_runner.py`
TOOLS = _AGENT_TOOLS
