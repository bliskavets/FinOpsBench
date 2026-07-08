from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose a list named ``TOOLS`` containing *smolagents* Tool objects that wrap
all public helpers in ``tools_augmented.py``.  The ``agent_runner.py`` script
imports this list and feeds it to ``ToolCallingAgent`` so the language-model
agent can invoke the underlying Python functions.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_plan_names,
    list_years_for_plan_category,
    fetch_trend_rate,
    calculate_percentage_point_difference,
    list_available_indicators,
    get_indicator_value,
)

###############################################################################
# Core tools – required for the optimal reasoning chain
###############################################################################


@_make_tool
def list_all_plan_names_tool() -> List[str]:  # noqa: D401 – short description
    """Return every benefit-plan name stored in the database.

    Args:
    Returns:
        A list of plan names exactly as they appear in the ``Plans`` table.
    """

    return list_all_plan_names()


@_make_tool
def list_years_for_plan_category_tool(plan_name: str, category_name: str) -> List[int]:
    """Return calendar years which have data for *(plan_name, category_name)*.

    Args:
        plan_name: Exact name from the ``Plans`` table (e.g. ``"U.S. Retiree"``).
        category_name: Rate-category label (e.g. ``"next_year"``).
    Returns:
        A sorted list of calendar years for which the requested combination is
        present in the ``TrendRates`` table.
    """

    return list_years_for_plan_category(plan_name, category_name)


@_make_tool
def fetch_trend_rate_tool(plan_name: str, category_name: str, year: int) -> float:
    """Retrieve a numeric trend-rate value.

    Args:
        plan_name: Plan label (e.g. ``"U.S. Retiree"``).
        category_name: Category label (e.g. ``"next_year"``).
        year: Calendar year whose rate should be fetched (e.g. ``2017``).
    Returns:
        The raw numeric rate such that ``7.5`` represents **7.50 %**.
    """

    return fetch_trend_rate(plan_name, category_name, year)


@_make_tool
def calculate_percentage_point_difference_tool(later_rate: float, earlier_rate: float) -> float:
    """Compute the percentage-point delta between two rates.

    Args:
        later_rate: Trend rate for the more recent year (e.g. ``7.5``).
        earlier_rate: Trend rate for the earlier year (e.g. ``6.75``).
    Returns:
        ``later_rate − earlier_rate`` rounded to *two* decimal places.
    """

    return calculate_percentage_point_difference(later_rate, earlier_rate)

###############################################################################
# Supplementary / decoy tools – *not* required for the canonical solution
###############################################################################


@_make_tool
def list_available_indicators_tool() -> List[str]:
    """List macro-economic indicators stored in the database.

    Args:
    Returns:
        A list of indicator labels (e.g. ``["CPI", "GDP_GROWTH", ...]``).
    """

    return list_available_indicators()


@_make_tool
def get_indicator_value_tool(year: int, indicator: str) -> float:
    """Return the value of a macro-economic *indicator* for a given year.

    Args:
        year: Calendar year (e.g. ``2019``).
        indicator: Indicator label (e.g. ``"CPI"``).
    Returns:
        The numeric value associated with *(year, indicator)*.
    """

    return get_indicator_value(year, indicator)

###############################################################################
# Public list imported by ``agent_runner.py``
###############################################################################

TOOLS = [
    list_all_plan_names_tool,
    list_years_for_plan_category_tool,
    fetch_trend_rate_tool,
    calculate_percentage_point_difference_tool,
    # Decoys
    list_available_indicators_tool,
    get_indicator_value_tool,
]
