from __future__ import annotations
"""tool_proxy.py – bridges the *smolagents* runner with the concrete tool
implementations that live in *agent.py* / *tools_augmented.py*.

The file simply re-exports the already-decorated tool callables defined in
*agent.py* and gathers them into the `TOOLS` list that `agent_runner.py`
expects to import.
"""

# ---------------------------------------------------------------------------
# Import the tool-wrappers that were already created in *agent.py*
# ---------------------------------------------------------------------------
from agent import (
    list_available_years_tool,
    list_metric_categories_tool,
    list_metrics_for_year_tool,
    fetch_metric_value_tool,
    fetch_equity_metrics_tool,
    calculate_percentage_change_tool,
    fetch_revenue_tool,
    fetch_net_income_tool,
)

# ---------------------------------------------------------------------------
# Public registry of tools exposed to the agent runner
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_years_tool,
    list_metric_categories_tool,
    list_metrics_for_year_tool,
    fetch_metric_value_tool,
    fetch_equity_metrics_tool,
    calculate_percentage_change_tool,
    fetch_revenue_tool,
    fetch_net_income_tool,
]
