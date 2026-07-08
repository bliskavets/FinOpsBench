"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~
A thin proxy that exposes the domain-specific tools (already wrapped with
`@smolagents.tools.tool` inside *agent.py*) to any external runner – for
instance the provided *agent_runner.py* script.

The only requirement is to supply a TOOLS list containing the callable
objects that *smolagents* understands.  We simply re-export the wrappers
created in *agent.py* so that there is a single, authoritative definition
of each tool.
"""

from __future__ import annotations

# Import the already-defined tool wrappers from agent.py.
# These wrappers are each decorated with `@smolagents.tools.tool`, which
# turns them into `Tool` objects that the *smolagents* runtime can invoke.
from agent import (
    search_indices_tool,
    get_index_id_by_exact_name_tool,
    list_year_end_dates_tool,
    get_cumulative_value_tool,
    compute_return_percentage_tool,
    list_all_indices_tool,
    get_holiday_name_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    search_indices_tool,
    get_index_id_by_exact_name_tool,
    list_year_end_dates_tool,
    get_cumulative_value_tool,
    compute_return_percentage_tool,
    list_all_indices_tool,
    get_holiday_name_tool,
]
