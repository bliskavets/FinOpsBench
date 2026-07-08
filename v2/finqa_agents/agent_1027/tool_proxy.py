from __future__ import annotations

"""tool_proxy.py – exposes the database helper functions contained in
`tools_augmented.py` as *smolagents*-compatible tools.

The file is intentionally minimal: we simply take every public helper exposed
by `tools_augmented.py`, wrap it with `@_make_tool`, and export them via the
`TOOLS` list so that `agent_runner.py` can import and use them.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw callables from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_quarterly_msr_data,
    list_quarters_available_for_year,
    get_quarterly_msr_value,
    get_year_end_msr_value,
    calculate_average,
    get_interest_rate_curve,
    list_msr_hedge_position_years,
    get_total_hedge_pnl_for_year,
)

###############################################################################
# Core MSR-related tools (required for the main reasoning chain)
###############################################################################

@_make_tool
def list_years_with_quarterly_msr_data_tool() -> List[int]:
    """Return a sorted list of calendar years that have at least one quarterly
    MSR fair-value record in the synthetic database.

    Returns:
        A list of years in ascending order (e.g., ``[2009, 2010, 2011]``).
    """
    return list_years_with_quarterly_msr_data()


@_make_tool
def list_quarters_available_for_year_tool(year: int) -> List[int]:
    """List the quarters (``1``-``4``) for which MSR data exists in *year*.

    Args:
        year: Calendar year, e.g. ``2011``.

    Returns:
        A list of integers such as ``[1, 2, 3, 4]`` indicating available
        quarters.
    """
    return list_quarters_available_for_year(year)


@_make_tool
def get_quarterly_msr_value_tool(year: int, quarter: int) -> float:
    """Return the MSR fair value (millions of USD) for ``(year, quarter)``.

    Args:
        year: Calendar year (e.g. ``2010``).
        quarter: Fiscal quarter (``1``-``4``).

    Returns:
        MSR fair value measured in millions of dollars.
    """
    return get_quarterly_msr_value(year, quarter)


@_make_tool
def get_year_end_msr_value_tool(year: int) -> float:
    """Convenience wrapper that fetches the **Q4** MSR fair value for *year*.

    Args:
        year: Calendar year whose year-end MSR value is requested.

    Returns:
        Q4 MSR fair value (millions of USD) for the supplied year.
    """
    return get_year_end_msr_value(year)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: A non-empty list of numeric values.

    Returns:
        The average of the provided numbers.
    """
    return calculate_average(numbers)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution
###############################################################################

@_make_tool
def get_interest_rate_curve_tool(date: str) -> List[Tuple[int, float]]:  # type: ignore[valid-type]
    """Return the interest-rate curve for *date*.

    Args:
        date: Reporting date in ISO format (e.g. ``'2011-12-31'``).

    Returns:
        A list of ``(tenor_years, rate_percent)`` tuples ordered by tenor.
    """
    return get_interest_rate_curve(date)


@_make_tool
def list_msr_hedge_position_years_tool() -> List[int]:
    """List the calendar years for which MSR hedge positions are recorded.

    Returns:
        Years sorted in ascending order (e.g., ``[2008, 2009, 2010]``).
    """
    return list_msr_hedge_position_years()


@_make_tool
def get_total_hedge_pnl_for_year_tool(year: int) -> float:
    """Return aggregated hedge P&L (millions of USD) for *year*.

    Args:
        year: Calendar year of interest, e.g. ``2012``.

    Returns:
        Total profit-and-loss across all MSR hedge positions for the given
        year.  The figure can be negative.
    """
    return get_total_hedge_pnl_for_year(year)

###############################################################################
# Export list of tools for agent_runner.py
###############################################################################

TOOLS = [
    # Essential tools
    list_years_with_quarterly_msr_data_tool,
    list_quarters_available_for_year_tool,
    get_quarterly_msr_value_tool,
    get_year_end_msr_value_tool,
    calculate_average_tool,
    # Optional / distractors
    get_interest_rate_curve_tool,
    list_msr_hedge_position_years_tool,
    get_total_hedge_pnl_for_year_tool,
]