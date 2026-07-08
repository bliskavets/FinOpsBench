from __future__ import annotations

"""
 ------------------------------------------------------------------------------
  tool_proxy.py
 ------------------------------------------------------------------------------
 This module exposes the finance-disclosure helpers contained in
 `tools_augmented.py` as *smolagents*-compatible tools.  It is purposely kept
 minimal so that **users can plug their own agent logic** (see `agent_runner.py`)
 while still leveraging the same underlying toolbox that ships with this
 synthetic environment.

 1.  Each public helper is wrapped with the `@_make_tool` decorator coming from
     `smolagents.tools.tool`.  The decorator auto-generates the JSON schema that
     the OpenAI Tool Calling interface requires.
 2.  The wrappers are collected into a single list `TOOLS`, which
     `agent_runner.py` imports.
 ------------------------------------------------------------------------------
"""

from typing import List, Dict, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_investments,
    search_investments_by_substring,
    get_investment_metadata,
    list_years_available,
    list_metrics_for_investment_year,
    get_metric_value_millions,
    compute_ratio,
    list_investments_by_country,
    top_n_investments_by_metric,
)

###############################################################################
# Wrapper functions (one per underlying helper)                               #
###############################################################################

@_make_tool
def list_all_investments_tool() -> List[str]:  # noqa: D401
    """Return an alphabetically sorted list with **all** investment names.

    Returns:
        A list of investment names (strings).
    """
    return list_all_investments()


@_make_tool
def search_investments_by_substring_tool(substring: str) -> List[str]:  # noqa: D401
    """Find investment names that contain *substring* (case-insensitive).

    Args:
        substring: Text fragment to look for inside each investment name,
            e.g. "bm&fbovespa".
    Returns:
        List of matching investment names.  Empty if no match is found.
    """
    return search_investments_by_substring(substring)


@_make_tool
def get_investment_metadata_tool(name: str) -> Optional[Dict[str, str]]:  # noqa: D401
    """Retrieve metadata (sector & country) about an investment.

    Args:
        name: Canonical investment name.
    Returns:
        Dictionary with keys ``sector`` and ``country`` – or ``None`` if the
        investment does not exist.
    """
    return get_investment_metadata(name)


@_make_tool
def list_years_available_tool(investment_name: str) -> List[int]:  # noqa: D401
    """List fiscal years for which any metric exists for the investment.

    Args:
        investment_name: Canonical investment name.
    Returns:
        Sorted list of years (integers).
    """
    return list_years_available(investment_name)


@_make_tool
def list_metrics_for_investment_year_tool(investment_name: str, year: int) -> List[str]:  # noqa: D401
    """Enumerate metric names available for a given investment/year.

    Args:
        investment_name: Canonical investment name.
        year: Four-digit fiscal year, e.g. 2012.
    Returns:
        Alphabetically sorted list of metric names.
    """
    return list_metrics_for_investment_year(investment_name, year)


@_make_tool
def get_metric_value_millions_tool(
    investment_name: str,
    year: int,
    metric_name: str,
) -> Optional[float]:  # noqa: D401
    """Return the numeric metric value (in millions) for the given parameters.

    Args:
        investment_name: Canonical investment name.
        year: Four-digit fiscal year.
        metric_name: Metric identifier such as ``"fair_value"`` or ``"cost_basis"``.
    Returns:
        Floating-point metric value or ``None`` if absent.
    """
    return get_metric_value_millions(investment_name, year, metric_name)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> str:  # noqa: D401
    """Compute *numerator / denominator* formatted to ``precision`` decimals.

    Args:
        numerator: Value that goes in the numerator.
        denominator: Value that goes in the denominator.
        precision: Number of decimal places in the returned string (default 2).
    Returns:
        Formatted ratio, e.g. "2.63".
    """
    return compute_ratio(numerator, denominator, precision)


@_make_tool
def list_investments_by_country_tool(country: str) -> List[str]:  # noqa: D401
    """Return investments domiciled in *country* (distraction helper).

    Args:
        country: Country name, case-insensitive – e.g. "Brazil".
    Returns:
        Alphabetically sorted list of investment names in that country.
    """
    return list_investments_by_country(country)


@_make_tool
def top_n_investments_by_metric_tool(
    year: int,
    metric_name: str,
    n: int = 3,
) -> List[Tuple[str, float]]:  # noqa: D401
    """Return the *n* investments with the highest value for a metric in a year.

    Args:
        year: Four-digit fiscal year.
        metric_name: Metric to rank by, e.g. "fair_value".
        n: Number of top records to return (default 3).
    Returns:
        List of tuples ``(investment_name, metric_value)`` ordered descending.
    """
    return top_n_investments_by_metric(year, metric_name, n)


###############################################################################
# Public export consumed by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    list_all_investments_tool,
    search_investments_by_substring_tool,
    get_investment_metadata_tool,
    list_years_available_tool,
    list_metrics_for_investment_year_tool,
    get_metric_value_millions_tool,
    compute_ratio_tool,
    list_investments_by_country_tool,
    top_n_investments_by_metric_tool,
]
