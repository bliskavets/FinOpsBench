from __future__ import annotations

"""tool_proxy.py
A lightweight proxy that exposes the exact same *smolagents* `Tool` objects
already declared in *agent.py*.  The `agent_runner.py` script imports the
`TOOLS` list from here to build its own `ToolCallingAgent`.
"""

from agent import (
    list_inventory_categories_tool,
    get_category_breakdown_tool,
    sum_amounts_tool,
    get_total_inventory_tool,
    calculate_percentage_tool,
    format_percentage_tool,
    # Distractor helpers --------------------------------------------------
    get_obsolete_inventory_amount_tool,
    get_random_years_with_data_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_inventory_categories_tool,
    get_category_breakdown_tool,
    sum_amounts_tool,
    get_total_inventory_tool,
    calculate_percentage_tool,
    format_percentage_tool,
    # Distractors (kept for parity with the full toolset)
    get_obsolete_inventory_amount_tool,
    get_random_years_with_data_tool,
]

# Optional tidy export list --------------------------------------------------
__all__ = ["TOOLS"]
