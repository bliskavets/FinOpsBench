from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A thin wrapper that exposes the helper functions defined in *tools_augmented.py*
through the `@tool` decorator provided by Hugging-Face's *smolagents* library.
The decorated callables are collected in the `TOOLS` list so that
`agent_runner.py` can simply `from tool_proxy import TOOLS` and pass them to a
`ToolCallingAgent`.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_report_dates,
    list_foreign_subsidiaries,
    get_cash_balance_bln,
    sum_numbers,
    difference,
    round_to_single_decimal,
)

###############################################################################
# Individual tool wrappers
###############################################################################


@_make_tool
def list_report_dates_tool() -> List[str]:
    """Return the universe of fiscal report dates available in the dataset.

    Returns:
        A list of ISO-formatted dates (yyyy-mm-dd) for which at least one
        subsidiary reported a cash-and-cash-equivalent balance.
    """

    return list_report_dates()


@_make_tool
def list_foreign_subsidiaries_tool() -> List[str]:
    """Return the names of subsidiaries that are classified as foreign.

    Returns:
        An alphabetically-sorted list of foreign subsidiary names.
    """

    return list_foreign_subsidiaries()


@_make_tool
def get_cash_balance_bln_tool(subsidiary_name: str, report_date: str) -> float:
    """Fetch a subsidiary's cash & cash-equivalent balance for a given date.

    Args:
        subsidiary_name: Exact legal name of the subsidiary (case-sensitive).
        report_date: ISO date string (yyyy-mm-dd) representing the reporting
            period end.
    Returns:
        The cash & cash-equivalent amount in *billions* of USD that the
        subsidiary reported on the specified date.
    """

    return get_cash_balance_bln(subsidiary_name, report_date)


@_make_tool
def sum_numbers_tool(numbers: List[float]) -> float:
    """Sum a sequence of numbers.

    Args:
        numbers: A list of numeric values to be added together.
    Returns:
        The arithmetic sum of *numbers* (no rounding applied).
    """

    return sum_numbers(numbers)


@_make_tool
def difference_tool(later_value: float, earlier_value: float) -> float:
    """Compute the numeric difference between two values.

    Args:
        later_value: The value corresponding to the later date.
        earlier_value: The value corresponding to the earlier date.
    Returns:
        The raw difference *later_value − earlier_value* (can be negative).
    """

    return difference(later_value, earlier_value)


@_make_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round a number to one decimal place.

    Args:
        value: Numeric value to round.
    Returns:
        The value rounded to a single decimal place (0.1 precision).
    """

    return round_to_single_decimal(value)


###############################################################################
# Registry consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_report_dates_tool,
    list_foreign_subsidiaries_tool,
    get_cash_balance_bln_tool,
    sum_numbers_tool,
    difference_tool,
    round_to_single_decimal_tool,
]
