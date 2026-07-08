from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helpers implemented in *tools_augmented.py* as callable **smolagents
tools** so that `agent_runner.py` can build a `ToolCallingAgent` around them.

Every public helper is wrapped with the `@tool` decorator supplied by
`smolagents`, which in turn auto-generates the JSON schema needed for
OpenAI-style function calling.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    search_instruments,
    list_years_for_instrument,
    get_gross_contractual_amount,
    compute_percentage_change,
    list_metrics,
    list_units,
    convert_unit,
    get_average_daily_balance,
)

###############################################################################
# Core tools – required to solve the task
###############################################################################


@_make_tool
def search_instruments_tool(keyword: str) -> List[str]:
    """Search for instrument names whose canonical form **or** synonym contains
    the provided *keyword* (case-insensitive substring search).

    Args:
        keyword: Substring to look for. Example: "letters of credit".

    Returns:
        A list of canonical instrument names that match the query. The list is
        empty when no match is found.
    """

    return search_instruments(keyword)


@_make_tool
def list_years_for_instrument_tool(instrument_name: str) -> List[int]:
    """Return the fiscal years for which *gross contractual amount* data exist.

    Args:
        instrument_name: Canonical name of the financial instrument (case
            insensitive).

    Returns:
        A sorted list of years, e.g. ``[2008, 2009]``. If the instrument is
        unknown or the metric is not present, an empty list is returned.
    """

    return list_years_for_instrument(instrument_name)


@_make_tool
def get_gross_contractual_amount_tool(
    instrument_name: str,
    year: int,
    unit: str = "millions",
) -> Optional[float]:
    """Retrieve the *gross contractual amount* for a given instrument & year.

    Args:
        instrument_name: Canonical instrument name (case insensitive).
        year: Calendar year (e.g. ``2009``).
        unit: Measurement unit for the returned value. Default = ``"millions"``.

    Returns:
        Numeric amount in the requested unit, or ``None`` when data is absent.
    """

    return get_gross_contractual_amount(instrument_name, year, unit)


@_make_tool
def compute_percentage_change_tool(
    old_amount: float,
    new_amount: float,
    decimals: int = 1,
) -> str:
    """Compute the percentage change between two numeric values.

    Args:
        old_amount: Baseline (denominator) value.
        new_amount: Value to compare against *old_amount*.
        decimals:   Number of decimal places to include in the result.

    Returns:
        A string formatted as a percentage with the requested precision, e.g.
        ``"-21.1%"`` or ``"5.3%"``.
    """

    return compute_percentage_change(old_amount, new_amount, decimals)


@_make_tool
def list_metrics_tool() -> List[str]:
    """List all metric names recognised by the system.

    Args:
        None

    Returns:
        Alphabetically sorted list of metric names.
    """

    return list_metrics()


@_make_tool
def list_units_tool() -> List[str]:
    """List every measurement unit available for data conversion.

    Args:
        None

    Returns:
        A list such as ``["plain", "thousands", "millions", "billions"]``.
    """

    return list_units()


@_make_tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* between two recognised units.

    Args:
        amount:    Numerical value to convert.
        from_unit: Current unit of *amount*.
        to_unit:   Desired unit for the output value.

    Returns:
        The converted value expressed in *to_unit*.
    """

    return convert_unit(amount, from_unit, to_unit)


@_make_tool
def get_average_daily_balance_tool(instrument_name: str, year: int) -> Optional[float]:
    """Return the *average daily balance* for the specified instrument & year.

    Although not required for the main question, it is exposed for completeness.

    Args:
        instrument_name: Canonical name of the financial instrument (case
            insensitive).
        year:            Target fiscal year (e.g. ``2009``).

    Returns:
        The average daily balance as a float, or ``None`` if the metric is not
        available for the requested combination.
    """

    return get_average_daily_balance(instrument_name, year)

###############################################################################
# The list that *agent_runner.py* imports
###############################################################################

TOOLS = [
    search_instruments_tool,
    list_years_for_instrument_tool,
    get_gross_contractual_amount_tool,
    compute_percentage_change_tool,
    list_metrics_tool,
    list_units_tool,
    convert_unit_tool,
    get_average_daily_balance_tool,
]
