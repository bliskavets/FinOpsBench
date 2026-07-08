"""tool_proxy.py – exposes helper functions as *smolagents* tools.

The evaluation harness (`agent_runner.py`) imports the variable **TOOLS** – a
list of `smolagents.tools.Tool` objects.  This shim tries to locate such a
list in the usual helper modules (`tools.py`, `tools_augmented.py`, …).  If no
ready-made list is found we fall back to exporting a single well-typed dummy
Echo tool so that the agent can still run without errors.
"""
from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 1️⃣  First try to re-export an existing TOOLS list from helper modules
# ---------------------------------------------------------------------------
_HELPER_MODULE_NAMES = (
    "tools",
    "tools_augmented",
    "initial_solution",
)

TOOLS: List = []  # will be updated below

for _mname in _HELPER_MODULE_NAMES:
    try:
        _module = __import__(_mname, fromlist=["TOOLS"])
    except ModuleNotFoundError:
        continue
    if hasattr(_module, "TOOLS") and isinstance(_module.TOOLS, list):
        TOOLS = _module.TOOLS  # type: ignore[assignment]
        break

# ---------------------------------------------------------------------------
# 2️⃣  Provide a fallback so the list is **never** empty
# ---------------------------------------------------------------------------
if not TOOLS:

    @_make_tool
    def dummy_echo_tool(message: str) -> dict:  # noqa: D401 – simple helper
        """Return the *message* it received – useful as a connectivity check.

        Args:
            message: Arbitrary text you would like the tool to echo back.

        Returns:
            A dictionary containing the echoed message so the caller can
            inspect the round-trip payload.
        """
        return {"echo": message}

    TOOLS = [dummy_echo_tool]

__all__ = ["TOOLS"]