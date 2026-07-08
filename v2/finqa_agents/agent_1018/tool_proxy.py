from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose a list called ``TOOLS`` that contains *smolagents*-compatible,
LLM-callable wrappers around the helper functions defined in
``tools_augmented.py``.

All heavy lifting is still done by the underlying helpers – the wrappers
only:
1. Add a docstring in *Google* style so that **smolagents** can extract the
   JSON schema (it validates that every argument mentioned in the function
   signature is documented).
2. Register the function as a tool via the ``@_make_tool`` decorator.
"""

from typing import Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain-specific helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_active_plans as _list_active_plans,
    get_assumption_value_for_year as _get_assumption_value_for_year,
    calculate_percentage_change as _calculate_percentage_change,
    format_percentage as _format_percentage,
    get_macro_economic_metrics as _get_macro_economic_metrics,
    get_yield as _get_yield,
)

###############################################################################
# LLM-callable wrappers -------------------------------------------------------
###############################################################################

@_make_tool
def list_active_plans_tool() -> List[Dict]:
    """Return basic information for *all* active retirement plans.

    Returns:
        List[Dict]: Each dictionary contains the keys ``plan_id``,
        ``plan_type`` and ``category``.
    """
    return _list_active_plans()


@_make_tool
def get_assumption_value_for_year_tool(plan_id: int, assumption_type: str, year: int) -> float:
    """Retrieve an assumption (e.g. *discount_rate*) for a given plan & year.

    Args:
        plan_id (int): Numeric identifier of the plan (obtainable via
            ``list_active_plans_tool``).
        assumption_type (str): Kind of assumption – for this exercise
            typically ``"discount_rate"``.
        year (int): Calendar year, e.g. ``2011``.

    Returns:
        float: The assumption value expressed in percent.
    """
    return _get_assumption_value_for_year(plan_id, assumption_type, year)


@_make_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between two numbers.

    Formula: ``((new_value − old_value) / old_value) × 100``.

    Args:
        new_value (float): The more recent / numerator value.
        old_value (float): The earlier / baseline denominator value.

    Returns:
        float: The computed percentage change.  A decrease will be negative.
    """
    return _calculate_percentage_change(new_value, old_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Render a float as a percentage string with a fixed number of decimals.

    Args:
        value (float): The numeric value to format (e.g. ``-10.416``).
        decimals (int, optional): Digits after the decimal point. Defaults to
            ``1``.

    Returns:
        str: Formatted value such as ``"-10.4%"``.
    """
    return _format_percentage(value, decimals)


###############################################################################
# Supplementary / *distractor* tools -----------------------------------------
###############################################################################

@_make_tool
def get_macro_economic_metrics_tool(year: int, scenario: str = "baseline") -> Dict:
    """Return synthetic macro-economic statistics for a given year & scenario.

    Args:
        year (int): Calendar year of interest.
        scenario (str, optional): Scenario label (default ``"baseline"``).

    Returns:
        Dict: Mapping with keys ``gdp_growth``, ``inflation`` and
        ``unemployment``.
    """
    return _get_macro_economic_metrics(year, scenario)


@_make_tool
def get_yield_tool(date_str: str, tenor_years: int) -> float:
    """Fetch a synthetic Treasury yield for the specified date & tenor.

    Args:
        date_str (str): Date in ``YYYY-MM-DD`` format.
        tenor_years (int): Tenor in whole years (e.g. ``10``).

    Returns:
        float: The yield expressed in percent.
    """
    return _get_yield(date_str, tenor_years)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_active_plans_tool,
    get_assumption_value_for_year_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    # The next two are distraction tools that still need to be exposed
    get_macro_economic_metrics_tool,
    get_yield_tool,
]
