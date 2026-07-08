"""tool_proxy.py

Proxy module that exposes the same tool-wrapped functions defined in
`agent.py` under a simple, import-friendly `TOOLS` list.  The
`agent_runner.py` script only needs this list, not the full agent logic,
so we simply re-export the already wrapped callables from `agent.py`.
"""
from __future__ import annotations

# Re-use the wrappers that are already declared (and decorated with
# @smolagents.tools.tool) inside `agent.py`.  Importing `agent` has no
# side-effects other than defining those functions, because its `main()`
# entry-point is guarded by the usual `if __name__ == "__main__":`.
from agent import (  # noqa: F401 — re-exporting imported names is intended
    list_metric_names_tool,
    get_metric_id_tool,
    list_available_years_tool,
    list_years_for_metric_tool,
    get_year_id_tool,
    get_metric_value_tool,
    percent_change_relative_to_later_year_tool,
    percent_change_relative_to_earlier_year_tool,
    random_financial_fact_tool,
)

# ---------------------------------------------------------------------------
# Public export expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_metric_names_tool,
    get_metric_id_tool,
    list_available_years_tool,
    list_years_for_metric_tool,
    get_year_id_tool,
    get_metric_value_tool,
    percent_change_relative_to_later_year_tool,
    percent_change_relative_to_earlier_year_tool,
    random_financial_fact_tool,
]
