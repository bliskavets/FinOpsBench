"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the exact same tool objects that are already defined (and properly
@_make_tool-decorated) inside *agent.py* so that *agent_runner.py* can build a
ToolCallingAgent without having to re-implement any wrappers.

The wrappers in *agent.py* already:
• import the underlying domain helpers from tools_augmented.py,
• decorate them with smolagents.tools.tool, and
• contain fully-specified Google-style docstrings (a smolagents requirement).

All we need to do here is import those ready-made tool objects and collect them
into the TOOLS list expected by *agent_runner.py*.
"""
from __future__ import annotations

# Re-use the tool wrappers that are defined in agent.py ----------------------
from agent import (
    find_period_id_tool,
    get_average_price_by_period_id_tool,
    get_average_price_tool,
    calculate_percentage_change_tool,
    list_periods_for_year_tool,
    get_remaining_buyback_budget_tool,
    get_month_number_tool,
)

# ---------------------------------------------------------------------------
# Public export: list of tool objects in the order presented in the prompt
# ---------------------------------------------------------------------------
TOOLS = [
    find_period_id_tool,
    get_average_price_by_period_id_tool,
    get_average_price_tool,
    calculate_percentage_change_tool,
    # supplementary / distraction tools
    list_periods_for_year_tool,
    get_remaining_buyback_budget_tool,
    get_month_number_tool,
]
