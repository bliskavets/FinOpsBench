"""tool_proxy.py

Exposes the financial-domain tools (wrapped with the smolagents `@tool` decorator)
so that `agent_runner.py` can import a single ``TOOLS`` list and hand it to the
`ToolCallingAgent`.

Rather than duplicating the wrapper logic, we simply *re-export* the already
prepared tool objects defined in ``agent.py``.
"""
from __future__ import annotations

# The decorated tool callables are defined in ``agent.py``.  Import and expose
# them here so that agent_runner.py can build the agent without knowing the
# internal details.
from agent import (
    list_all_grants_tool,
    find_grant_ids_by_date_tool,
    find_grant_ids_by_keyword_tool,
    get_grant_fair_value_million_tool,
    list_components_for_grant_tool,
    get_component_amount_million_tool,
    difference_tool,
    percentage_tool,
    average_fair_value_of_noise_grants_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_grants_tool,
    find_grant_ids_by_date_tool,
    find_grant_ids_by_keyword_tool,
    get_grant_fair_value_million_tool,
    list_components_for_grant_tool,
    get_component_amount_million_tool,
    difference_tool,
    percentage_tool,
    average_fair_value_of_noise_grants_tool,  # distraction tool
]
