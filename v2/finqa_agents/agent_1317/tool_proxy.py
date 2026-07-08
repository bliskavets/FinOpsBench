"""tool_proxy.py
Expose the domain-specific helpers from `agent.py` as a list called `TOOLS`
so that `agent_runner.py` can wire them into a *smolagents* `ToolCallingAgent`.

The heavy lifting—wrapping each low-level helper from `tools_augmented.py`
with the `@smolagents.tools.tool` decorator—has already been done in
`agent.py`.  Therefore we simply re-export those ready-made Tool objects
and aggregate them inside the ``TOOLS`` list expected by
`agent_runner.py`.
"""
from __future__ import annotations

# Import the already-decorated Tool objects from agent.py --------------------
from agent import (
    list_all_metrics,
    search_metrics,
    get_metric_id,
    get_available_dates,
    get_metric_value,
    get_latest_metric_value,
    calculate_percentage,
    compute_year_over_year_change,
)

# ---------------------------------------------------------------------------
# Public constant consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_metrics,
    search_metrics,
    get_metric_id,
    get_available_dates,
    get_metric_value,
    get_latest_metric_value,
    calculate_percentage,
    compute_year_over_year_change,  # distractor – still exposed for parity
]
