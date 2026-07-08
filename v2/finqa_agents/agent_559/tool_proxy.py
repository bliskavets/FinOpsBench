"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Proxy module that exposes the *same* LLM-callable tools already defined
in `agent.py` so that external runners (e.g. `agent_runner.py`) can simply
import `tool_proxy.TOOLS` and obtain the decorated tool objects.

No additional wrapping logic is necessary—we just re-export the functions
from `agent.py`, where they have already been decorated with
`@smolagents.tools.tool`.
"""
from __future__ import annotations

# Import the module where the original tool wrappers are defined.
# This avoids duplicating code and guarantees the exact same behaviour
# across different entry-points.
import agent as _agent

# ---------------------------------------------------------------------------
# Re-export individual tool functions
# ---------------------------------------------------------------------------
list_available_metrics_tool = _agent.list_available_metrics_tool
list_years_for_metric_tool = _agent.list_years_for_metric_tool
list_metric_sources_tool = _agent.list_metric_sources_tool
get_metric_value_tool = _agent.get_metric_value_tool
compute_percent_change_tool = _agent.compute_percent_change_tool
fetch_random_financial_note_tool = _agent.fetch_random_financial_note_tool

# ---------------------------------------------------------------------------
# Aggregate into the TOOLS list expected by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_metrics_tool,
    list_years_for_metric_tool,
    list_metric_sources_tool,
    get_metric_value_tool,
    compute_percent_change_tool,
    fetch_random_financial_note_tool,
]
