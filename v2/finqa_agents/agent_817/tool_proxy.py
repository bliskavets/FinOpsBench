"""tool_proxy.py – exposes the set of @_make_tool-decorated callables
that the agent_runner.py script expects under the name `TOOLS`.

Rather than duplicating code, we simply re-export the already-defined tool
wrappers from agent.py.  Those wrappers are each decorated with
`@smolagents.tools.tool`, so they already include the JSON schema metadata
required by *smolagents*.
"""
from __future__ import annotations

# All decorated tool wrappers live inside agent.py; import and re-export them.
from agent import (
    list_all_category_names_tool,
    list_category_names_by_type_tool,
    get_category_type_tool,
    get_yearly_expenditure_tool,
    get_second_generation_leasing_costs_tool,
    get_other_deferred_leasing_costs_tool,
    sum_yearly_expenditures_by_type_tool,
    calculate_percentage_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_category_names_tool,
    list_category_names_by_type_tool,
    get_category_type_tool,
    get_yearly_expenditure_tool,
    get_second_generation_leasing_costs_tool,
    get_other_deferred_leasing_costs_tool,
    sum_yearly_expenditures_by_type_tool,
    calculate_percentage_tool,
]
