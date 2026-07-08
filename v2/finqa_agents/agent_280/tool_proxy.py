from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the finance-domain helper utilities located in *tools_augmented.py* as
smolagents-compatible *tools* so that they can be consumed by `agent_runner.py`.

Each helper is wrapped with `@smolagents.tools.tool` which lets smolagents
convert the regular Python function into a JSON-schema aware *Tool* object that
an LLM can call at run-time.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_fiscal_year_id,
    get_depreciation_category_id,
    get_depreciation_amount,
    get_additions_during_year,
    get_deductions_during_year,
    list_available_years,
    list_depreciation_categories,
    get_property_disposal_total,
)

###############################################################################
# Wrapper functions (decorated so smolagents can introspect arguments)
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(calendar_year: int) -> int:
    """Return the internal *primary-key* identifier for a given calendar year.

    Args:
        calendar_year: Regular calendar year such as **2009**.
    Returns:
        The corresponding `id` value from the `fiscal_year` reference table.
    """

    return get_fiscal_year_id(calendar_year)


@_make_tool
def get_depreciation_category_id_tool(category_name: str) -> int:
    """Map a depreciation *category name* to its primary-key identifier.

    Args:
        category_name: Label like "additions" or "deductions".
    Returns:
        Identifier from the `depreciation_category` table.
    """

    return get_depreciation_category_id(category_name)


@_make_tool
def get_depreciation_amount_tool(
    year_id: int, *, category_id: int, unit: str = "thousand_usd"
) -> int:
    """Fetch the monetary amount recorded for a (year, category, unit) tuple.

    Args:
        year_id: Primary-key from `fiscal_year`.
        category_id: Primary-key from `depreciation_category`.
        unit: Monetary unit filter (default **"thousand_usd"**).
    Returns:
        The requested amount as a positive integer.
    """

    return get_depreciation_amount(year_id, category_id, unit)


@_make_tool
def get_additions_during_year_tool(calendar_year: int) -> int:
    """Return the *additions* booked **during** the specified calendar year.

    Args:
        calendar_year: Year whose in-year additions you wish to retrieve.
    Returns:
        Positive integer amount (thousands of USD).
    """

    return get_additions_during_year(calendar_year)


@_make_tool
def get_deductions_during_year_tool(calendar_year: int) -> int:
    """Return the *deductions* booked **during** the specified calendar year.

    Args:
        calendar_year: Year whose in-year deductions you wish to retrieve.
    Returns:
        Positive integer amount (thousands of USD).
    """

    return get_deductions_during_year(calendar_year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """List all calendar years present in the synthetic database.

    Args:
    Returns:
        A sorted list of calendar years.
    """

    return list_available_years()


@_make_tool
def list_depreciation_categories_tool() -> List[str]:
    """Return every depreciation category stored in the reference table.

    Args:
    Returns:
        List of category names (e.g., "additions", "deductions", ...).
    """

    return list_depreciation_categories()


@_make_tool
def get_property_disposal_total_tool(calendar_year: int) -> int:
    """Sum of property-disposal sale prices for a given year. (Decoy tool.)

    Args:
        calendar_year: Year for which to aggregate disposal proceeds.
    Returns:
        Aggregate sale price (positive integer, USD).
    """

    return get_property_disposal_total(calendar_year)


###############################################################################
# The list that `agent_runner.py` imports
###############################################################################

TOOLS = [
    get_fiscal_year_id_tool,
    get_depreciation_category_id_tool,
    get_depreciation_amount_tool,
    get_additions_during_year_tool,
    get_deductions_during_year_tool,
    list_available_years_tool,
    list_depreciation_categories_tool,
    get_property_disposal_total_tool,
]