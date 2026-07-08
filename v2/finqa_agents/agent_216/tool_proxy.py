from __future__ import annotations

"""Proxy module that exposes the domain-specific helper functions in
`tools_augmented.py` as *smolagents* compatible tools.

Each wrapper is created via the `@_make_tool` decorator so that the
`agent_runner.py` script can import the list named `TOOLS` and pass it to a
`ToolCallingAgent` instance.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw Python helpers that actually do the work.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_liquidity_categories,
    get_liquidity_amount_for_year_and_category,
    compute_sum,
    calculate_percent_change,
    get_capital_raises_total_for_year,
    get_key_ratio,
)

# ---------------------------------------------------------------------------
# Wrap each helper with @tool so that smolagents can call them.
# ---------------------------------------------------------------------------


@_make_tool
def list_liquidity_categories_tool(year: int) -> List[str]:
    """Return the liquidity component names that exist for *year*.

    Args:
        year: Fiscal year (e.g. ``2006``).

    Returns:
        A list such as ``["cash", "cash_equivalents", "marketable_securities"]``.
    """

    return list_liquidity_categories(year)


@_make_tool
def get_liquidity_amount_for_year_and_category_tool(year: int, category: str) -> float:
    """Return the amount (in millions of USD) for the specified *category* and *year*.

    Args:
        year: Fiscal year of interest (e.g. ``2005``).
        category: Liquidity category (e.g. ``"cash"``).

    Returns:
        The amount stored in the database for the given category/year.
    """

    return get_liquidity_amount_for_year_and_category(year, category)


@_make_tool
def compute_sum_tool(values: List[float]) -> float:
    """Return the arithmetic sum of the numeric *values* supplied.

    Args:
        values: A list of numbers to be added together.

    Returns:
        The sum of *values*.
    """

    return compute_sum(values)


@_make_tool
def calculate_percent_change_tool(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute the percent change from *old_value* to *new_value* and format it.

    Args:
        new_value: The later (more recent) numeric value.
        old_value: The earlier value to compare against.
        decimals: Number of decimal places to appear in the output string.

    Returns:
        A string such as ``"86.9%"`` representing the percent change.
    """

    return calculate_percent_change(new_value, old_value, decimals)


# ---------------------------------------------------------------------------
# Additional (noise) tools – not needed for the optimal reasoning path but
# provided to mirror the full public surface exposed in tools_augmented.py.
# ---------------------------------------------------------------------------


@_make_tool
def get_capital_raises_total_for_year_tool(year: int) -> float:
    """Return the total capital-raises amount (in millions USD) for *year*.

    Args:
        year: Calendar year to query.

    Returns:
        Sum of all capital raises in the specified year.
    """

    return get_capital_raises_total_for_year(year)


@_make_tool
def get_key_ratio_tool(year: int, ratio_name: str) -> float:
    """Return a synthetic key financial ratio for *year*.

    Args:
        year: Fiscal year (e.g. ``2006``).
        ratio_name: Name of the ratio (e.g. ``"current_ratio"``).

    Returns:
        The numeric ratio value.
    """

    return get_key_ratio(year, ratio_name)


# ---------------------------------------------------------------------------
# The list that `agent_runner.py` expects to import.
# ---------------------------------------------------------------------------
TOOLS = [
    list_liquidity_categories_tool,
    get_liquidity_amount_for_year_and_category_tool,
    compute_sum_tool,
    calculate_percent_change_tool,
    # Noise helpers ------------------------------------------------------
    get_capital_raises_total_for_year_tool,
    get_key_ratio_tool,
]
