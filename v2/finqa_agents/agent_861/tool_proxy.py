from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Adapter that re-exports every helper in *tools_augmented.py* as a
smolagents-compatible tool.

Each wrapper is decorated with `@_make_tool` and contains a fully-specified
Google-style docstring so that *smolagents* can derive a JSON schema without
error.
"""

from typing import List, Tuple

# ---------------------------------------------------------------------------
# Import real business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_metrics_for_year,
    get_share_metric_amount,
    get_basic_average_shares,
    get_diluted_average_shares,
    get_effect_of_dilutive_awards,
    list_fiscal_years,
    get_share_repurchases,
    list_available_kpis,
    get_other_kpi_value,
)

# ---------------------------------------------------------------------------
# Gracefully handle environments where *smolagents* might be missing
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – unit-test safety

    def _make_tool(func):  # type: ignore
        """Fallback no-op decorator when *smolagents* is unavailable."""

        return func


# ---------------------------------------------------------------------------
# Core share-related tools (required to solve the task)
# ---------------------------------------------------------------------------

@_make_tool
def list_metrics_for_year_tool(year: int) -> List[str]:
    """Return all share-metric names stored for *year*.

    Args:
        year: Fiscal year to inspect (e.g. ``2008``).

    Returns:
        A list containing every metric string present for the supplied fiscal
        year, sorted alphabetically.
    """

    return list_metrics_for_year(year)


@_make_tool
def get_share_metric_amount_tool(year: int, metric: str) -> float:
    """Fetch the numeric value of a share metric for a given year.

    Args:
        year: Fiscal year (e.g. ``2008``).
        metric: Metric name such as ``"basic"``, ``"diluted"`` or
            ``"dilutive_effect"``.

    Returns:
        The numeric amount associated with the *metric* for the specified
        fiscal year expressed in **millions of shares**.
    """

    return get_share_metric_amount(year, metric)


@_make_tool
def get_basic_average_shares_tool(year: int) -> float:
    """Return weighted-average *basic* shares outstanding for *year*.

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Weighted-average basic shares outstanding in millions.
    """

    return get_basic_average_shares(year)


@_make_tool
def get_diluted_average_shares_tool(year: int) -> float:
    """Return weighted-average *diluted* shares outstanding for *year*.

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Weighted-average diluted shares outstanding in millions.
    """

    return get_diluted_average_shares(year)


@_make_tool
def get_effect_of_dilutive_awards_tool(year: int) -> float:
    """Return the incremental effect of dilutive awards for *year*.

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Incremental shares (millions) attributable to dilutive stock options
        and other equity awards.
    """

    return get_effect_of_dilutive_awards(year)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – **not required** for the optimal plan
# ---------------------------------------------------------------------------

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """List every fiscal year present in the synthetic data warehouse.

    Args:
        None

    Returns:
        A list of fiscal years sorted in ascending order.
    """

    return list_fiscal_years()


@_make_tool
def get_share_repurchases_tool(year: int) -> Tuple[float, float]:
    """Return share-repurchase statistics for *year*.

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        Tuple ``(shares_repurchased_millions, cost_million_usd)``.
    """

    return get_share_repurchases(year)


@_make_tool
def list_available_kpis_tool(year: int) -> List[str]:
    """Return miscellaneous KPI names stored for *year* (decoy utility).

    Args:
        year: Fiscal year (e.g. ``2008``).

    Returns:
        List of KPI name strings.
    """

    return list_available_kpis(year)


@_make_tool
def get_other_kpi_value_tool(year: int, kpi_name: str) -> float:
    """Retrieve the value of an arbitrary KPI for *year* (distraction).

    Args:
        year: Fiscal year (e.g. ``2008``).
        kpi_name: Name of the KPI to fetch (e.g. ``"ROIC"``).

    Returns:
        Numeric KPI value.
    """

    return get_other_kpi_value(year, kpi_name)


# ---------------------------------------------------------------------------
# The list imported by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    list_metrics_for_year_tool,
    get_share_metric_amount_tool,
    get_basic_average_shares_tool,
    get_diluted_average_shares_tool,
    get_effect_of_dilutive_awards_tool,
    # Distraction tools
    list_fiscal_years_tool,
    get_share_repurchases_tool,
    list_available_kpis_tool,
    get_other_kpi_value_tool,
]
