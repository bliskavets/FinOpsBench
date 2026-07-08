"""tool_proxy.py
----------------------------------
Expose the list of *smolagents* Tool objects that wrap the low-level helper
functions found in *tools_augmented.py*.

Instead of re-implementing those wrappers here, we simply re-export the
already-defined Tool objects from *agent.py*.  This guarantees that exactly
the same tools (schemas, names, docstrings) are used regardless of whether the
agent is instantiated via *agent.py* (our internal CLI) or via the external
*agent_runner.py* provided by the user.
"""
from __future__ import annotations

# The Tool objects have already been constructed (via the @_make_tool decorator)
# inside *agent.py*.  We import and re-export them here so that *agent_runner.py*
# can access them via the global ``TOOLS`` variable.
from agent import (
    list_financial_categories_tool,
    get_category_description_tool,
    list_revenue_items_in_category_tool,
    get_amount_of_revenue_item_tool,
    get_item_percentage_in_category_tool,
    convert_to_billions_tool,
    get_aggregate_amount_in_category_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_financial_categories_tool,
    get_category_description_tool,
    list_revenue_items_in_category_tool,
    get_amount_of_revenue_item_tool,
    get_item_percentage_in_category_tool,
    convert_to_billions_tool,
    get_aggregate_amount_in_category_tool,
]
