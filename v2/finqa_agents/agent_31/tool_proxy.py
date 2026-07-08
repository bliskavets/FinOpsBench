from __future__ import annotations

"""tool_proxy.py
A thin proxy that exposes the *actual* data-access helpers implemented in
``tools_augmented.py`` as smolagents-compatible *tools*.

Only the lightweight wrappers live here – all business logic (SQL, etc.) is
kept in *tools_augmented.py*.  Each wrapper is tagged with the
``@smolagents.tools.tool`` decorator so that HuggingFace **smolagents** can
discover and invoke them automatically.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real helper functions – these do all the heavy lifting.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_metric_codes_for_year,
    list_quarters_for_year_and_metric,
    get_metric_value,
    get_remediation_costs_for_year,  # decoy / distraction
)

# ---------------------------------------------------------------------------
# Wrapper tools – nothing more than docstrings + thin delegation layer
# ---------------------------------------------------------------------------


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return **all** fiscal years that have any data in the internal database.

    Example:
        [2013, 2014, 2015, 2016, 2017, 2018]

    Returns:
        A chronologically sorted list of fiscal-year integers.
    """

    return list_fiscal_years()


@_make_tool
def list_metric_codes_for_year_tool(year: int) -> List[str]:
    """List metric identifiers stored for the specified *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2016``).
    Returns:
        A list like ``["revenue_pct", "gross_profit_pct"]``.
    """

    return list_metric_codes_for_year(year)


@_make_tool
def list_quarters_for_year_and_metric_tool(year: int, metric_code: str) -> List[str]:
    """Return quarter names that contain *metric_code* for *year*.

    Args:
        year: Fiscal year (e.g. 2016).
        metric_code: Metric identifier such as ``"revenue_pct"``.
    Returns:
        Quarter names ordered chronologically, e.g. ``["first", "second", "third", "fourth"]``.
    """

    return list_quarters_for_year_and_metric(year, metric_code)


@_make_tool
def get_metric_value_tool(year: int, quarter: str, metric_code: str) -> float:
    """Fetch the numeric value for ``(year, quarter, metric_code)``.

    Args:
        year: Fiscal year.
        quarter: Quarter name – one of ``"first"``, ``"second"``, ``"third"``, ``"fourth"``.
        metric_code: Metric identifier (e.g. ``"revenue_pct"``).
    Returns:
        The requested metric value as a float.
    """

    return get_metric_value(year, quarter, metric_code)


# ----------------------------  Distractor tool  -----------------------------


@_make_tool
def get_remediation_costs_for_year_tool(year: int) -> Dict[int, float]:
    """Environmental remediation costs (in million USD) mapped by site id.

    This tool is **not** required for solving the average-revenue task but is
    intentionally exposed to enlarge the action space for the agent.

    Args:
        year: Fiscal year.
    Returns:
        Mapping ``site_id → cost_in_millions_USD``.
    """

    return get_remediation_costs_for_year(year)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_fiscal_years_tool,
    list_metric_codes_for_year_tool,
    list_quarters_for_year_and_metric_tool,
    get_metric_value_tool,
    get_remediation_costs_for_year_tool,  # decoy
]
