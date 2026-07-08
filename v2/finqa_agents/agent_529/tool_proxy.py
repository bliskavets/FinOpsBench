from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose *smolagents*-compatible wrappers around the domain-specific helper
functions defined in ``tools_augmented.py``.

The ``agent_runner.py`` script expects to import a list named ``TOOLS`` whose
members are **already decorated** via ``@smolagents.tools.tool`` so that the
LLM can invoke them through the JSON-based tool-calling interface.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_series_names_by_category,
    map_ticker_to_series_name,
    get_year_end_value,
    compute_difference,
    compute_ratio,
    list_calendar_dates_for_year,
    get_random_macro_indicator,
)

###############################################################################
# Primary tools (essential to the canonical reasoning path)                   #
###############################################################################


@_make_tool
def list_series_names_by_category_tool(category: str) -> List[str]:
    """Return every series name that belongs to *category*.

    Args:
        category: A category label such as ``"equity"`` or ``"index"``.

    Returns:
        A list of series names that are mapped to *category*, sorted
        alphabetically by the underlying SQL query.
    """

    return list_series_names_by_category(category)


@_make_tool
def map_ticker_to_series_name_tool(ticker: str) -> str:
    """Translate a *friendly* ticker label into the canonical DB series name.

    Args:
        ticker: One of ``"citi"``, ``"sp500"`` or ``"sp_financials"``.

    Returns:
        The exact series name stored in the SQLite tables, e.g.
        ``"CITI_TOTAL_RETURN"``.
    """

    return map_ticker_to_series_name(ticker)


@_make_tool
def get_year_end_value_tool(series_name: str, year: int) -> float:
    """Fetch the cumulative-return value recorded on the final trading day.

    Args:
        series_name: Canonical series identifier (e.g., ``"SP500_TOTAL_RETURN"``).
        year: Four-digit calendar year whose *December* year-end value is
            required.

    Returns:
        The cumulative total-return index value for *series_name* at the end of
        *year*.
    """

    return float(get_year_end_value(series_name, year))


@_make_tool
def compute_difference_tool(minuend: float, subtrahend: float) -> float:
    """Compute the arithmetic difference ``minuend − subtrahend``.

    Args:
        minuend: The value from which *subtrahend* will be subtracted.
        subtrahend: The value to subtract.

    Returns:
        The numeric difference ``minuend − subtrahend``.
    """

    return compute_difference(minuend, subtrahend)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``numerator / denominator`` with divide-by-zero protection.

    Args:
        numerator: The dividend of the division.
        denominator: The divisor – must be non-zero.

    Returns:
        The computed ratio.

    Raises:
        ZeroDivisionError: If *denominator* equals zero.
    """

    return compute_ratio(numerator, denominator)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################


@_make_tool
def list_calendar_dates_for_year_tool(year: int) -> List[str]:
    """Return every calendar-date string that belongs to *year* (unsorted).

    Args:
        year: Four-digit calendar year.

    Returns:
        A list of date strings (e.g., ``"31-dec-2013"``) for the requested
        year.
    """

    return list_calendar_dates_for_year(year)


@_make_tool
def get_random_macro_indicator_tool(year: int) -> float:
    """Return a fabricated macroeconomic indicator for *year* (pure noise).

    Args:
        year: Four-digit calendar year.

    Returns:
        A deterministic yet meaningless floating-point number tied to *year*.
    """

    return float(get_random_macro_indicator(year))

###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    list_series_names_by_category_tool,
    map_ticker_to_series_name_tool,
    get_year_end_value_tool,
    compute_difference_tool,
    compute_ratio_tool,
    list_calendar_dates_for_year_tool,
    get_random_macro_indicator_tool,
]
