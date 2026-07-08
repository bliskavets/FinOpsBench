"""tool_proxy.py – bridges `agent_runner.py` with the domain-specific
LLM tools that were already wrapped (with the `@_make_tool` decorator) inside
`agent.py`.

The file exposes a single public variable – `TOOLS` – which is the list of
`smolagents` Tool objects that the runner needs in order to construct its
`ToolCallingAgent`.
"""

from __future__ import annotations

from typing import List

# ---------------------------------------------------------------------------
# Import the *already-wrapped* tool objects from `agent.py`.  Each of these was
# decorated with `@_make_tool`, therefore the imported names are ready for
# consumption by *smolagents* – no further wrapping is required.
# ---------------------------------------------------------------------------

from agent import (
    search_facilities_tool,
    get_facility_metric_tool,
    get_net_proceeds_tool,
    list_use_of_proceeds_tool,
    sum_use_by_category_keyword_tool,
    calculate_percentage_tool,
    # The following are supplementary / red-herring tools; they are not strictly
    # necessary for the optimal reasoning chain but we expose them to keep the
    # toolset identical to what is available in `agent.py` and `tools_augmented.py`.
    get_leverage_ratio_tool,
    facility_overview_tool,
)

# ---------------------------------------------------------------------------
# Public interface expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS: List = [
    search_facilities_tool,
    get_facility_metric_tool,
    get_net_proceeds_tool,
    list_use_of_proceeds_tool,
    sum_use_by_category_keyword_tool,
    calculate_percentage_tool,
    # Extras
    get_leverage_ratio_tool,
    facility_overview_tool,
]
