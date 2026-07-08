"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~
Proxy module that exposes the exact same **wrapped** tools already defined
inside ``agent.py`` so that *agent_runner.py* can import them without pulling
in the whole agent-construction logic.

Nothing new is implemented here – we simply re-export the decorated tool
functions and gather them into the ``TOOLS`` list expected by the runner.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Re-export the decorated tool functions created in *agent.py*
# ---------------------------------------------------------------------------
from agent import (
    list_active_facilities_tool,
    list_all_facilities_tool,
    get_aliases_for_facility_tool,
    get_latest_metric_for_facility_tool,
    get_latest_metric_for_multiple_tool,
    get_covenant_snapshot_tool,
    compute_total_credit_limit_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_active_facilities_tool,
    list_all_facilities_tool,
    get_aliases_for_facility_tool,
    get_latest_metric_for_facility_tool,
    get_latest_metric_for_multiple_tool,
    get_covenant_snapshot_tool,
    compute_total_credit_limit_tool,
]

__all__ = ["TOOLS"]
