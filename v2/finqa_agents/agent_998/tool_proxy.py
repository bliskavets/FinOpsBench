from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose **smolagents-compatible** wrappers around the helper functions defined
in `tools_augmented.py`.  Each wrapper is adorned with the
`@smolagents.tools.tool` decorator so that the evaluation harness can build a
`ToolCallingAgent` from the exposed `TOOLS` list.

SMOLAGENTS REQUIREMENT
----------------------
`smolagents` parses the docstring of every registered tool to auto-generate a
JSON schema.  Therefore **every parameter must be documented**.  The earlier
version of this file failed because some parameters were undocumented.  This
revision adds fully-specified *Args* sections for each such function.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain helpers (the real logic lives here) --------------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_categories,
    get_receipt_amount,
    sum_receipts_for_category,
    calculate_percentage,
    get_combined_receipts_all_categories,
)

# ---------------------------------------------------------------------------
# Smolagents-wrapped tool functions -----------------------------------------
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[str]:
    """Return every year label present in the synthetic finance database.

    Args:
        None
    Returns:
        A list of year labels, e.g. ["2003", "2004", "total"].
    """

    return list_available_years()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all category names that exist in the database.

    Args:
        None
    Returns:
        A list of category names such as ["core", "misc", "regional"].
    """

    return list_categories()


@_make_tool
def get_receipt_amount_tool(year_label: str, category_name: str) -> int:  # noqa: D401
    """Fetch the rental-receipt amount (in *thousands* USD).

    Args:
        year_label: Year identifier to query (e.g. "2004", "total").
        category_name: Category within that year (e.g. "core").
    Returns:
        The amount in *thousands* of U.S. dollars corresponding to the
        provided year/category keys.
    """

    return get_receipt_amount(year_label, category_name)


@_make_tool
def sum_receipts_for_category_tool(category_name: str, include_total_row: bool = False) -> int:  # noqa: D401
    """Aggregate receipts across **all** years for a single category.

    Args:
        category_name: Category whose receipts will be aggregated (e.g. "core").
        include_total_row: If ``True`` the synthetic "total" row is included;
            if ``False`` (default) it is excluded to avoid double counting.
    Returns:
        The summed amount (in thousands USD) for the specified category.
    """

    return sum_receipts_for_category(category_name, include_total_row)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, decimals: int = 1) -> str:  # noqa: D401
    """Express *part* as a percentage of *whole* and format with a % symbol.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        decimals: Number of decimal places to retain in the result (default 1).
    Returns:
        Percentage string (for example "14.3%").
    """

    return calculate_percentage(part, whole, decimals)


@_make_tool
def get_combined_receipts_all_categories_tool(year_label: str) -> int:  # noqa: D401
    """Return the **sum** of receipts across *all* categories for a year.

    Warning:
        This mixes core data with noise categories and is *not* required for
        the optimal solution.  It exists mainly as a distraction.

    Args:
        year_label: Year identifier whose receipts should be summed (e.g. "2004").
    Returns:
        Combined amount in thousands USD for the given year across every
        category.
    """

    return get_combined_receipts_all_categories(year_label)


# ---------------------------------------------------------------------------
# Public constant imported by agent_runner.py -------------------------------
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    list_categories_tool,
    get_receipt_amount_tool,
    sum_receipts_for_category_tool,
    calculate_percentage_tool,
    get_combined_receipts_all_categories_tool,
]
