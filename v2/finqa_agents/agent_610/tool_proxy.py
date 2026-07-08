from __future__ import annotations

"""tool_proxy.py
-------------------------------------------------------------------------------
A lightweight *proxy* that exposes the exact same tool objects already defined
(and correctly wrapped with `@_make_tool`) inside `agent.py`.  The evaluation
harness – via `agent_runner.py` – simply imports `TOOLS` from this module and
passes it straight to `smolagents.ToolCallingAgent`.

By delegating to the wrappers in `agent.py` we avoid duplicating code and we
remain perfectly in-sync with any future changes to the underlying tool
signatures or documentation.
-------------------------------------------------------------------------------
"""

# The decorated Tool objects are created in `agent.py`.  We merely re-export
# them so that `agent_runner.py` can access them without importing the whole
# agent logic.

from agent import (
    list_all_entities_tool,
    get_entity_type_tool,
    list_years_for_entity_tool,
    get_most_recent_year_tool,
    get_cumulative_return_tool,
    compare_two_numbers_tool,
    average_daily_price_tool,
    entities_by_sector_tool,
)

# The list that the runner expects ------------------------------------------------
TOOLS = [
    list_all_entities_tool,
    get_entity_type_tool,
    list_years_for_entity_tool,
    get_most_recent_year_tool,
    get_cumulative_return_tool,
    compare_two_numbers_tool,
    # Optional / distraction tools
    average_daily_price_tool,
    entities_by_sector_tool,
]
