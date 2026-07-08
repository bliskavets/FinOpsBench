from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers implemented in *tools_augmented.py* as
smolagents-compatible tools so that *agent_runner.py* can import and use
them.  The wrappers do **not** add any new logic – they simply forward the
call to the underlying helper while providing a rich docstring that
smolagents uses to infer the JSON schema for the function signature.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level helpers that perform the real work (defined elsewhere)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_adjustment_categories as _list_adjustment_categories,
    list_adjustments_in_category as _list_adjustments_in_category,
    get_adjustment_amount_by_year as _get_adjustment_amount_by_year,
    sum_numbers as _sum_numbers,
)

# ---------------------------------------------------------------------------
# Tool wrappers – one thin wrapper per helper, decorated with @_make_tool
# ---------------------------------------------------------------------------


@_make_tool
def list_adjustment_categories_tool() -> List[Dict]:
    """Return every high-level capital-adjustment category that exists.

    Returns:
        List[Dict]: A list where each element is a dictionary with keys:
            • id   (int)  – primary-key identifier of the category.
            • name (str)  – human-readable category name.
    """

    return _list_adjustment_categories()


@_make_tool
def list_adjustments_in_category_tool(category_id: int) -> List[Dict]:
    """List all individual adjustments that belong to *category_id*.

    Args:
        category_id (int): Identifier obtained from
            ``list_adjustment_categories_tool``.

    Returns:
        List[Dict]: A list of dictionaries (one per adjustment) with keys:
            • id          (int)  – adjustment identifier.
            • description (str)  – textual description of the adjustment.
    """

    return _list_adjustments_in_category(category_id)


@_make_tool
def get_adjustment_amount_by_year_tool(adjustment_id: int, fiscal_year: int) -> int:
    """Fetch the numeric amount (in millions) for an adjustment in a given year.

    Args:
        adjustment_id (int): Identifier from
            ``list_adjustments_in_category_tool``.
        fiscal_year   (int): Fiscal year of interest (e.g., 2013).

    Returns:
        int: The adjustment's amount expressed in **millions of USD**.
    """

    return _get_adjustment_amount_by_year(adjustment_id, fiscal_year)


@_make_tool
def sum_numbers_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of the provided integers.

    Args:
        numbers (List[int]): A list of integers.

    Returns:
        int: The sum of *numbers*.
    """

    return _sum_numbers(numbers)


# ---------------------------------------------------------------------------
# Public list of tool objects expected by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_adjustment_categories_tool,
    list_adjustments_in_category_tool,
    get_adjustment_amount_by_year_tool,
    sum_numbers_tool,
]
