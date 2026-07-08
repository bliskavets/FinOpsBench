"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the list of @_make_tool-decorated callables (*TOOLS*) that a
`smolagents.ToolCallingAgent` will use.  We simply re-export the already
prepared wrappers from *agent.py* so that there is a single source of truth
for tool definitions / doc-strings.
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# We rely on the wrappers that are defined inside *agent.py* **only** when the
# `smolagents` package is available (which the evaluation harness guarantees –
# see the explicit import in *agent_runner.py*).  Importing them avoids having
# to duplicate code or doc-strings and keeps the project DRY.
# ---------------------------------------------------------------------------
from agent import (
    list_all_metrics_tool,
    get_available_years_for_metric_tool,
    filter_years_between_tool,
    get_metric_amount_tool,
    compute_arithmetic_mean_tool,
    get_macro_indicator_value_tool,  # noise / distraction
    get_project_capex_tool,          # noise / distraction
)

# ---------------------------------------------------------------------------
# Public constant consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metrics_tool,
    get_available_years_for_metric_tool,
    filter_years_between_tool,
    get_metric_amount_tool,
    compute_arithmetic_mean_tool,
    get_macro_indicator_value_tool,  # optional / decoy
    get_project_capex_tool,          # optional / decoy
]
