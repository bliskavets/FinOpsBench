"""tool_proxy.py
──────────────────────────────────────────────────────────────────────────────
Expose the list of tool objects that a *smolagents* `ToolCallingAgent` needs
in **agent_runner.py**.

The domain-specific helper functions are already wrapped with the
`@smolagents.tools.tool` decorator inside *agent.py* where they are collected
into the list variable `_WRAPPED_TOOLS`.

For simplicity (and to avoid duplicating code), we **re-export** that same
list here under the canonical name `TOOLS` expected by *agent_runner.py*.
"""

from __future__ import annotations

# Import the list prepared in `agent.py`.  Importing the module is inexpensive –
# it only defines functions and does **not** execute its CLI entry-point because
# that is guarded by the usual `if __name__ == "__main__":` check.
from agent import _WRAPPED_TOOLS as TOOLS  # noqa: F401 – re-export under new name

# Nothing else to do – `TOOLS` is now a list of fully-formed smolagents Tool
# objects ready to be passed straight into `ToolCallingAgent`.
