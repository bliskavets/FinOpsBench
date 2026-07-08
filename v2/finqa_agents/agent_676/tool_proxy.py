"""tool_proxy.py

Expose the same set of smolagents-compatible tool objects that are already
created (and fully documented) inside agent.py so that *agent_runner.py* can
import them without having to duplicate any wrapper logic.
"""

from agent import (
    list_capex_categories_tool,
    list_event_types_tool,
    get_total_additions_for_category_tool,
    get_total_sales_for_category_tool,
    get_total_impairments_for_category_tool,
    get_yearly_net_capex_tool,
    get_yearly_gross_additions_tool,
    compute_percentage_tool,
)

# ---------------------------------------------------------------------------
# Public catalogue consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_capex_categories_tool,
    list_event_types_tool,
    get_total_additions_for_category_tool,
    get_total_sales_for_category_tool,
    get_total_impairments_for_category_tool,
    get_yearly_net_capex_tool,
    get_yearly_gross_additions_tool,
    compute_percentage_tool,
]
