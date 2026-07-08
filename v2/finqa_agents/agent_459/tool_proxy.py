"""tool_proxy.py

Expose the list of tool objects that *agent_runner.py* expects.  We simply
reuse the already-decorated tool wrappers defined in *agent.py* so that we
avoid duplicating code and keep a single source of truth for the tool
specifications / doc-strings.
"""
from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# Import the tool wrappers that are already decorated with `@_make_tool` in
# agent.py.  Each imported symbol is therefore a *Tool* instance compatible
# with the smolagents runtime.
# ---------------------------------------------------------------------------
from agent import (
    get_investment_id,
    get_year_end_investment_value,
    compute_percentage_return,
    format_as_percent,
    list_entities,
    get_quarterly_value,
    get_yearly_dividend,
)

# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS: List = [
    get_investment_id,
    get_year_end_investment_value,
    compute_percentage_return,
    format_as_percent,
    list_entities,
    get_quarterly_value,
    get_yearly_dividend,
]
