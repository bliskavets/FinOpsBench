"""tool_proxy.py – thin re-export layer
-------------------------------------------------
This file exposes the list of smolagents-compatible *tool* objects that the
`agent_runner.py` script expects.  We simply import the already defined,
`@_make_tool`-decorated callables from *agent.py* and bundle them into the
`TOOLS` list.

Keeping a single source of truth (the original wrappers in *agent.py*) avoids
code duplication and guarantees that both the standalone agent as well as any
external runner (such as *agent_runner.py*) operate on the exact same tool
implementations.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Re-export the decorated tool callables from *agent.py*
# ---------------------------------------------------------------------------
from agent import (
    list_obligation_categories_tool,
    get_category_id_tool,
    list_years_for_category_tool,
    get_obligation_amount_tool,
    convert_thousands_to_millions_tool,
    sum_amounts_tool,
    # Distractor tools – included for completeness
    list_instruments_tool,
    get_latest_quote_price_tool,
)

# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_obligation_categories_tool,
    get_category_id_tool,
    list_years_for_category_tool,
    get_obligation_amount_tool,
    convert_thousands_to_millions_tool,
    sum_amounts_tool,
    # Distractor tools
    list_instruments_tool,
    get_latest_quote_price_tool,
]
