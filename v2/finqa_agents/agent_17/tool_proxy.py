from __future__ import annotations
"""tool_proxy.py

A *thin re-export* of the @_make_tool-decorated helpers that are already
constructed in `agent.py`.  This lets external scripts such as
`agent_runner.py` obtain the canonical `TOOLS` list without duplicating any
wrapper code.
"""

# The actual tool functions (already wrapped with `@_make_tool`) live in
# `agent.py`.  We simply import and re-export the list here.
from agent import TOOLS as _TOOLS  # noqa: F401 – imported for re-export only

# Re-export under the expected public name so that
# `from tool_proxy import TOOLS` works seamlessly.
TOOLS = list(_TOOLS)  # make an explicit copy to avoid accidental mutation

__all__: list[str] = ["TOOLS"]
