"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the *same* tool functions that are defined (and already wrapped with
`@smolagents.tools.tool`) inside `agent.py` so that they can be consumed by
`agent_runner.py` via a simple `from tool_proxy import TOOLS` import.

The proxy merely re-exports those wrappers and assembles them into the
`TOOLS` list expected by *smolagents*.
"""
from __future__ import annotations

from typing import List

# Import the tool-wrapper functions that are defined in *agent.py*.
# They are already decorated with `@smolagents.tools.tool`, therefore they
# are ready to be passed directly to a ToolCallingAgent.
from agent import (
    list_years_with_intangible_data_tool,
    get_intangible_components_tool,
    sum_amounts_tool,
    calculate_average_tool,
    # Decoy / supplementary tools
    list_financial_metrics_tool,
    get_financial_metric_value_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS: List = [
    list_years_with_intangible_data_tool,
    get_intangible_components_tool,
    sum_amounts_tool,
    calculate_average_tool,
    # Decoys – included to mirror the full toolset
    list_financial_metrics_tool,
    get_financial_metric_value_tool,
]
