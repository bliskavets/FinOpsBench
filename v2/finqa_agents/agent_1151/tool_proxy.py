from __future__ import annotations

"""
tool_proxy.py
=============
Proxy layer that exposes all *augmented* database helpers as **smolagents**
compatible tools so that `agent_runner.py` (or any other script) can simply do:

    from tool_proxy import TOOLS

and obtain a ready-made list of `Tool` objects.
"""

from typing import Optional, List, Union

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_financial_item_id,
    get_yearly_amount_thousands,
    convert_units,
    get_amortisation_schedule_id,
    get_amortisation_expense_millions,
    add_numbers,
    list_financial_items,
    list_amortisation_schedules,
)

###############################################################################
# Core analytic tools                                                         #
###############################################################################

@_make_tool
def get_financial_item_id_tool(item_name: str) -> int:
    """Return the surrogate identifier of a named financial statement item.

    Args:
        item_name: Human-readable label (e.g. "Accumulated Amortisation").

    Returns:
        Integer *item_id* used internally by the SQLite database.
    """
    return get_financial_item_id(item_name)


@_make_tool
def get_yearly_amount_thousands_tool(year: int, item_id: int) -> int:
    """Retrieve the monetary amount (in thousands of USD) for *(year, item)*.

    Args:
        year: Fiscal year of interest (e.g. 2005).
        item_id: Identifier obtained via `get_financial_item_id_tool`.

    Returns:
        Amount expressed in **thousands** of dollars.
    """
    return get_yearly_amount_thousands(year=year, item_id=item_id)


@_make_tool
def convert_units_tool(
    amount: Union[int, float],
    from_unit: str,
    to_unit: str,
    rounding: Optional[int] = 1,
) -> float:
    """Convert a monetary *amount* between supported units (thousands ↔ millions).

    Args:
        amount: Numeric value to be converted.
        from_unit: Unit of the input ("thousands" or "millions").
        to_unit: Desired output unit ("thousands" or "millions").
        rounding: Number of decimals to keep; *None* to disable rounding.

    Returns:
        Converted amount as a float.
    """
    return convert_units(amount, from_unit=from_unit, to_unit=to_unit, rounding=rounding)


@_make_tool
def get_amortisation_schedule_id_tool(description: str) -> int:
    """Return the *schedule_id* that corresponds to a given description.

    Args:
        description: Schedule name, e.g. "Intangible Assets Amortisation Forecast".

    Returns:
        Integer identifier for the schedule.
    """
    return get_amortisation_schedule_id(description)


@_make_tool
def get_amortisation_expense_millions_tool(schedule_id: int, year: int) -> float:
    """Fetch forecast amortisation expense for a schedule/year (in millions USD).

    Args:
        schedule_id: Identifier obtained from `get_amortisation_schedule_id_tool`.
        year: Fiscal year of interest (e.g. 2006).

    Returns:
        Expense in **millions** of dollars.
    """
    return get_amortisation_expense_millions(schedule_id=schedule_id, year=year)


@_make_tool
def add_numbers_tool(a: Union[int, float], b: Union[int, float]) -> float:
    """Return the arithmetic sum of *a* and *b*.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        The value `a + b`.
    """
    return add_numbers(a, b)

###############################################################################
# Supplementary / distractor tools                                            #
###############################################################################

@_make_tool
def list_financial_items_tool() -> List[str]:
    """List every financial item present in the database.

    Returns:
        Alphabetically-sorted list of item names.
    """
    return list_financial_items()


@_make_tool
def list_amortisation_schedules_tool() -> List[str]:
    """Return descriptions of all amortisation schedules in the database.

    Returns:
        Alphabetically-sorted list of schedule descriptions.
    """
    return list_amortisation_schedules()


###############################################################################
# Public export                                                               #
###############################################################################

TOOLS = [
    get_financial_item_id_tool,
    get_yearly_amount_thousands_tool,
    convert_units_tool,
    get_amortisation_schedule_id_tool,
    get_amortisation_expense_millions_tool,
    add_numbers_tool,
    list_financial_items_tool,
    list_amortisation_schedules_tool,
]
