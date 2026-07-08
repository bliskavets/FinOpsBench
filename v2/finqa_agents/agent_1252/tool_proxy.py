"""tool_proxy.py

This module exposes thin wrappers around the helpers in *tools_augmented.py*
as *smolagents* tools.  Each wrapper adds a fully-specified Google-style
docstring so that *smolagents* can auto-generate the JSON schema it needs.

The exposed list `TOOLS` is imported by `agent_runner.py`.
"""
from __future__ import annotations

from typing import List, Dict, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_year_id,
    list_instruments_for_year,
    get_maturity_for_instrument_and_year,
    get_total_maturity_for_year,
    get_total_maturities_by_category,
    sum_amounts,
    calculate_relative_percentage,
    list_years_where_maturity_exceeds,
)

###############################################################################
# 🛠️  Tool wrappers – now with explicit, schema-friendly docstrings
###############################################################################

@_make_tool
def get_year_id_tool(calendar_year: int) -> int:  # type: ignore[valid-type]
    """Return the internal surrogate key for a given calendar year.

    Args:
        calendar_year: Four-digit calendar year (e.g. ``2010``).

    Returns:
        The integer primary-key (*year_id*) used inside the SQLite database.
    """
    return get_year_id(calendar_year)


@_make_tool
def list_instruments_for_year_tool(calendar_year: int) -> List[str]:  # type: ignore[valid-type]
    """List the names of all debt instruments with a scheduled maturity in a year.

    Args:
        calendar_year: Four-digit year for which to fetch instrument names.

    Returns:
        A list of instrument names that have a maturity scheduled in the given
        year.
    """
    return list_instruments_for_year(calendar_year)


@_make_tool
def get_maturity_for_instrument_and_year_tool(
    instrument_name: str, 
    calendar_year: int,
) -> int:  # type: ignore[valid-type]
    """Return the scheduled maturity for a single instrument in a year.

    Args:
        instrument_name: Exact name of the debt instrument.
        calendar_year: Four-digit year whose maturity amount you want.

    Returns:
        The maturity amount expressed in **thousands of USD** for the specified
        instrument/year pair.
    """
    return get_maturity_for_instrument_and_year(instrument_name, calendar_year)


@_make_tool
def get_total_maturity_for_year_tool(calendar_year: int) -> int:  # type: ignore[valid-type]
    """Return the *total* scheduled debt maturity for a calendar year.

    Args:
        calendar_year: Four-digit year (e.g. ``2006``).

    Returns:
        Total maturity expressed in thousands of U.S. dollars.
    """
    return get_total_maturity_for_year(calendar_year)


@_make_tool
def get_total_maturities_by_category_tool(calendar_year: int) -> Dict[str, int]:  # type: ignore[valid-type]
    """Break down total maturity for a year by instrument category.

    Args:
        calendar_year: Four-digit year whose maturity breakdown is requested.

    Returns:
        A mapping of ``category → total_amount_thousands`` for the specified
        year.
    """
    return get_total_maturities_by_category(calendar_year)


@_make_tool
def sum_amounts_tool(amounts: List[Union[int, float]]) -> int:  # type: ignore[valid-type]
    """Return the arithmetic sum of a list of numeric values.

    Args:
        amounts: A sequence of numbers (ints or floats) to be added together.

    Returns:
        The *integer* sum of the supplied numbers.
    """
    return sum_amounts(amounts)  # type: ignore[arg-type]


@_make_tool
def calculate_relative_percentage_tool(
    value: Union[int, float], 
    reference: Union[int, float],
) -> str:  # type: ignore[valid-type]
    """Express *value* as a percentage of *reference*.

    Args:
        value: The numerator of the ratio.
        reference: The denominator of the ratio.  Must be non-zero.

    Returns:
        A percentage string rounded to the nearest whole percent and suffixed
        with the ``%`` character (e.g. ``"114%"``).
    """
    return calculate_relative_percentage(value, reference)


@_make_tool
def list_years_where_maturity_exceeds_tool(threshold_thousands: int) -> List[int]:  # type: ignore[valid-type]
    """Return years whose total maturity exceeds a threshold.

    Args:
        threshold_thousands: Threshold amount expressed in thousands of U.S.
            dollars.  All calendar years with a total scheduled maturity above
            this value will be returned.

    Returns:
        A list of calendar years (ints) that meet the criterion.
    """
    return list_years_where_maturity_exceeds(threshold_thousands)

###############################################################################
# 📜  Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    get_year_id_tool,
    list_instruments_for_year_tool,
    get_maturity_for_instrument_and_year_tool,
    get_total_maturity_for_year_tool,
    get_total_maturities_by_category_tool,
    sum_amounts_tool,
    calculate_relative_percentage_tool,
    list_years_where_maturity_exceeds_tool,
]
