"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Proxy module that exposes the tool objects (wrapped via
`smolagents.tools.tool`) that an LLM agent can call.  We simply re-export the
wrapper objects already defined inside *agent.py* to avoid repeating the same
boiler-plate.  The resulting ``TOOLS`` list is therefore fully compatible with
what *agent_runner.py* expects.
"""

from __future__ import annotations

# All wrapper Tool objects were already created inside `agent.py` so we can
# import and re-export them directly.
from agent import _TOOL_OBJECTS as TOOLS  # noqa: F401

# Nothing else to do – `TOOLS` is now a list of Tool objects ready for use by
# `agent_runner.py`.  Keeping the public surface minimal on purpose.
