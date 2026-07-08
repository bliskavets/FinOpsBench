from __future__ import annotations

"""Proxy layer that exposes every helper from *tools_augmented.py* as a
`smolagents`-compatible tool.

Only thin wrappers are provided – all business logic lives in
*tools_augmented.py*.  Each wrapper carries a fully-specified Google-style
 docstring so that *smolagents* can derive an accurate JSON schema for
function calling.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_regions,
    get_region_id,
    list_years,
    get_calendar_year_id,
    list_plan_type_codes,
    get_plan_type_id,
    get_expense,
    compute_average,
    get_total_expense_region_year,
    convert_currency,
)

# ---------------------------------------------------------------------------
# Core tools – required for the primary reasoning chain
# ---------------------------------------------------------------------------

@_make_tool
def list_regions_tool() -> List[str]:
    """Return every geographical region present in the dataset.

    Args:
    Returns:
        A list of region names (e.g., ["U.K.", "U.S."]).
    """
    return list_regions()


@_make_tool
def get_region_id_tool(name: str) -> int:
    """Translate a region *name* into its surrogate integer identifier.

    Args:
        name: Human-readable region name such as "U.K.".
    Returns:
        Internal numeric id used by the database.
    """
    return get_region_id(name)


@_make_tool
def list_years_tool() -> List[int]:
    """Return all calendar years for which any data exist.

    Args:
    Returns:
        A list of four-digit calendar years (e.g., [2016, 2017, 2018]).
    """
    return list_years()


@_make_tool
def get_calendar_year_id_tool(year: int) -> int:
    """Convert a calendar *year* into its internal identifier.

    Args:
        year: Four-digit calendar year (e.g., 2018).
    Returns:
        Surrogate integer id used by the database.
    """
    return get_calendar_year_id(year)


@_make_tool
def list_plan_type_codes_tool() -> List[str]:
    """List every plan-type short code available in the dataset.

    Args:
    Returns:
        List of codes such as ["DC", "DB", "PR"].
    """
    return list_plan_type_codes()


@_make_tool
def get_plan_type_id_tool(code: str) -> int:
    """Translate a plan-type *code* (e.g., "DC") into its internal id.

    Args:
        code: Short plan-type code.
    Returns:
        Surrogate integer id used in the database.
    """
    return get_plan_type_id(code)


@_make_tool
def get_expense_tool(region_id: int, year_id: int, plan_type_id: int) -> float:
    """Return the expense for a given (region, year, plan-type) triple.

    Args:
        region_id: Surrogate id of the region (see `get_region_id_tool`).
        year_id:   Surrogate id of the calendar year.
        plan_type_id: Surrogate id of the plan type.
    Returns:
        Expense amount expressed in millions of USD.
    """
    return get_expense(region_id, year_id, plan_type_id)


@_make_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values: Non-empty list of numeric values.
    Returns:
        Arithmetic mean of the supplied numbers.
    """
    return compute_average(values)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – correct but *not* required
# ---------------------------------------------------------------------------

@_make_tool
def get_total_expense_region_year_tool(region_name: str, year: int) -> float:
    """Return total expense for *all* plan types of a region in a given year.

    Args:
        region_name: Human-readable region name (e.g., "U.K.").
        year:        Four-digit calendar year (e.g., 2018).
    Returns:
        Total expense across every plan type, in millions of USD.
    """
    return get_total_expense_region_year(region_name, year)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str = "USD", to_currency: str = "EUR") -> float:
    """Convert *amount* from one currency to another (toy converter).

    Args:
        amount:        Monetary amount to convert.
        from_currency: ISO code of the source currency (default "USD").
        to_currency:   ISO code of the target currency (default "EUR").
    Returns:
        Converted amount using a fixed exchange rate (see docs).
    """
    return convert_currency(amount, from_currency, to_currency)

# ---------------------------------------------------------------------------
# Public list of tools expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_regions_tool,
    get_region_id_tool,
    list_years_tool,
    get_calendar_year_id_tool,
    list_plan_type_codes_tool,
    get_plan_type_id_tool,
    get_expense_tool,
    compute_average_tool,
    # distractions
    get_total_expense_region_year_tool,
    convert_currency_tool,
]
