"""tool_proxy.py

Expose the domain-specific tools (decorated with `smolagents.tools.tool`) so
that external scripts – in particular *agent_runner.py* – can import a single
`TOOLS` list and pass it straight into `ToolCallingAgent`.

Rather than re-defining the wrappers, we simply re-export the ones that are
already defined in *agent.py*.  This guarantees we stay fully aligned with the
main agent implementation and avoid maintenance duplication.
"""

from __future__ import annotations

# Import the already-decorated tool wrappers from `agent.py`
from agent import (
    get_opening_balance_tool,
    list_valuation_events_tool,
    sum_event_amounts_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_pension_asset_value_tool,  # distractor
    get_market_index_close_tool,   # distractor
)

# ---------------------------------------------------------------------------
# Public registry consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_opening_balance_tool,
    list_valuation_events_tool,
    sum_event_amounts_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    get_pension_asset_value_tool,  # distractor
    get_market_index_close_tool,   # distractor
]
