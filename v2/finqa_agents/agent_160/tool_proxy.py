from __future__ import annotations

"""tool_proxy.py
Expose the same finance-domain tool wrappers defined in *agent.py* so that
`agent_runner.py` can import a single `TOOLS` list without duplicating code.

We simply import the already-decorated tool functions from *agent.py* and
re-export them in the order expected by the runner.
"""

# ---------------------------------------------------------------------------
# Import tool wrappers from agent.py (these are already decorated by
# smolagents' @_make_tool, producing the correct Tool objects).
# ---------------------------------------------------------------------------
from agent import (
    get_net_revenue_tool,
    get_variance_component_id_tool,
    get_variance_amount_by_id_tool,
    compute_difference_tool,
    compute_percentage_tool,
    # Optional / auxiliary tools
    list_all_variance_components_tool,
    get_revenue_breakdown_tool,
    get_department_total_expense_tool,
    get_component_variances_for_period_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    get_net_revenue_tool,
    get_variance_component_id_tool,
    get_variance_amount_by_id_tool,
    compute_difference_tool,
    compute_percentage_tool,
    # extras (included for completeness / potential exploration)
    list_all_variance_components_tool,
    get_revenue_breakdown_tool,
    get_department_total_expense_tool,
    get_component_variances_for_period_tool,
]
