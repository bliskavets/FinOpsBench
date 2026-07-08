"""tool_proxy.py – exposes the same wrapped smol-agents tools that are
already defined in `agent.py`, so that `agent_runner.py` can import them
through a simple `TOOLS` list.

We merely re-export the Tool objects created (with the @_make_tool decorator)
in `agent.py` and gather them into the TOOLS list expected by
`agent_runner.py`.
"""

from __future__ import annotations

# Re-use the tool wrappers that were already built in `agent.py`
# (they are smol-agents `Tool` objects thanks to the @_make_tool decorator).
from agent import (
    list_runs_for_year_tool,
    get_run_details_tool,
    get_diversification_benefit_for_run_tool,
    compute_difference_tool,
    round_to_int_tool,
    list_failed_runs_tool,
    get_var_component_breakdown_tool,
)

# ---------------------------------------------------------------------------
# Public registry consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_runs_for_year_tool,
    get_run_details_tool,
    get_diversification_benefit_for_run_tool,
    compute_difference_tool,
    round_to_int_tool,
    list_failed_runs_tool,
    get_var_component_breakdown_tool,
]
