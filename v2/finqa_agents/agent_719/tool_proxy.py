"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the list of *smolagents* tool objects that the external
`agent_runner.py` expects to import as ``TOOLS``.

Rather than re-implement each wrapper here, we simply re-export the tool
functions that are already declared (and properly decorated with
`@smolagents.tools.tool`) inside ``agent.py``.
"""
from __future__ import annotations

from typing import List

# Import the tool wrappers that were defined in `agent.py`.
# These are already decorated with `@tool`, so they are ready for use.
from agent import (
    resolve_metric_alias_tool,
    list_metric_value_ids_tool,
    get_value_and_unit_by_id_tool,
    list_all_aliases_for_metric_tool,
    list_metric_value_ids_any_timeframe_tool,
    get_metric_description_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS: List = [
    resolve_metric_alias_tool,
    list_metric_value_ids_tool,
    get_value_and_unit_by_id_tool,
    list_all_aliases_for_metric_tool,
    list_metric_value_ids_any_timeframe_tool,
    get_metric_description_tool,
]
