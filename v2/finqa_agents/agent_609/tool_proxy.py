"""tool_proxy.py – Export the *smolagents*-compatible tool objects
that the evaluation harness (agent_runner.py) expects.

Rather than redefining the wrappers here, we **reuse** the already-defined
and properly-documented tool functions from *agent.py*.  Those wrappers are
fully decorated with `@smolagents.tools.tool`, so they already carry the
JSON-schema metadata required by the `ToolCallingAgent`.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# We simply re-export the decorated tool functions that are defined in agent.py
# ---------------------------------------------------------------------------
from agent import (  # noqa: F401  (re-exported names are used via TOOLS list)
    list_all_metrics_tool,
    get_metric_id_by_name_tool,
    list_reporting_bases_tool,
    get_metric_value_tool,
    compute_difference_tool,
    format_as_percentage_tool,
    fetch_yearly_summary_tool,
    get_random_metric_sample_tool,
)

# ---------------------------------------------------------------------------
# Public list that agent_runner.py will import
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metrics_tool,
    get_metric_id_by_name_tool,
    list_reporting_bases_tool,
    get_metric_value_tool,
    compute_difference_tool,
    format_as_percentage_tool,
    fetch_yearly_summary_tool,  # optional helper
    get_random_metric_sample_tool,  # distraction tool
]
