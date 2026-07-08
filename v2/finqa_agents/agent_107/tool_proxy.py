"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers from *tools_augmented.py* as smolagents
compatible tools so that `agent_runner.py` can import and pass them to the
ToolCallingAgent.

Every public tool is wrapped with the `@_make_tool` decorator.  The wrapper
functions are intentionally thin: they simply forward the call to the real
implementation while providing a rich docstring for automatic JSON-schema
extraction done by *smolagents*.
"""

from __future__ import annotations

from typing import List, Dict

# ---------------------------------------------------------------------------
# Third-party import – the decorator that turns a function into an OpenAI
#                   tool description understood by *smolagents*.
# ---------------------------------------------------------------------------
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain logic we want to expose.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_derivative_types,
    find_derivative_types_containing,
    list_years_for_derivative,
    get_notional_record,
    convert_to_million,
    calculate_ratio,
    get_latest_year,
    average_notional_for_year,
)

###############################################################################
#                       Thin wrappers around real tools                       #
###############################################################################


@_make_tool
def list_derivative_types_tool() -> List[str]:
    """Return **all** derivative instrument types present in the database.

    Returns:
        List[str]: Alphabetically sorted derivative names (e.g. "interest_rate_swap").
    """

    return list_derivative_types()


@_make_tool
def find_derivative_types_containing_tool(keyword: str) -> List[str]:
    """Case-insensitive search for derivative types containing *keyword*.

    Args:
        keyword (str): Sub-string to look for in derivative names.

    Returns:
        List[str]: Matching derivative names ordered alphabetically.
    """

    return find_derivative_types_containing(keyword)


@_make_tool
def list_years_for_derivative_tool(derivative_type: str) -> List[int]:
    """List the fiscal years for which data exists for *derivative_type*.

    Args:
        derivative_type (str): Exact derivative name (e.g. "foreign_currency_hedge").

    Returns:
        List[int]: Sorted list of fiscal years with available notional amounts.
    """

    return list_years_for_derivative(derivative_type)


@_make_tool
def get_notional_record_tool(year: int, derivative_type: str) -> Dict[str, str | float]:
    """Fetch the raw notional amount and its unit for a derivative/year pair.

    Args:
        year (int): Fiscal year (e.g., 2003).
        derivative_type (str): Derivative name.

    Returns:
        dict: ``{"amount": float, "unit": str}`` where *unit* is "million" or "billion".
    """

    return get_notional_record(year, derivative_type)


@_make_tool
def convert_to_million_tool(amount: float, unit: str) -> float:
    """Convert an *amount* expressed in *unit* to millions of USD.

    Args:
        amount (float): Numeric value to convert.
        unit   (str): Either "million" or "billion".

    Returns:
        float: Equivalent amount in **millions**.
    """

    return convert_to_million(amount, unit)


@_make_tool
def calculate_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> float:
    """Compute ``numerator / denominator`` rounded to *precision* decimal places.

    Args:
        numerator (float): Value placed on top of the fraction.
        denominator (float): Value placed at the bottom (must be non-zero).
        precision (int, optional): Decimal precision; defaults to 2.

    Returns:
        float: Rounded ratio.
    """

    return calculate_ratio(numerator, denominator, precision)


# ---------------------------- supplementary tools ---------------------------

@_make_tool
def get_latest_year_tool() -> int:
    """Return the most recent fiscal year present in the database.

    Returns:
        int: Latest year containing any notional data.
    """

    return get_latest_year()


@_make_tool
def average_notional_for_year_tool(year: int) -> float:
    """Compute the average notional (in millions) across **all** derivatives for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Mean notional amount in millions of USD.
    """

    return average_notional_for_year(year)


###############################################################################
#                      Public export consumed by agent_runner                 #
###############################################################################

TOOLS = [
    list_derivative_types_tool,
    find_derivative_types_containing_tool,
    list_years_for_derivative_tool,
    get_notional_record_tool,
    convert_to_million_tool,
    calculate_ratio_tool,
    # extras
    get_latest_year_tool,
    average_notional_for_year_tool,
]
