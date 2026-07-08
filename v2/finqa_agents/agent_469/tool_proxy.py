from __future__ import annotations

"""tool_proxy.py – lightweight bridge that exposes the helpers in
`tools_augmented.py` as *smolagents*-compatible tools.  The *agent_runner.py*
script simply imports the symbol ``TOOLS`` defined here to obtain the complete
registry.

Every function that takes *parameters* must have a Google-style docstring that
lists *all* arguments, otherwise ``smolagents`` will raise an exception while
building the JSON schema.  We therefore provide a fully-specified docstring for
**each** wrapped tool below.
"""

from typing import List, Dict, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers                               
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_movements_for_year as _get_movements_for_year,
    filter_movements_by_type as _filter_movements_by_type,
    calculate_absolute_change as _calculate_absolute_change,
    calculate_percentage_change as _calculate_percentage_change,
    list_product_lines as _list_product_lines,
    get_total_claims_for_product_line_year as _get_total_claims_for_product_line_year,
    count_unresolved_claims as _count_unresolved_claims,
)

###############################################################################
# Core tools – required for answering the warranty-reserve question          #
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the synthetic database.

    Returns:
        List[int]: Fiscal years in ascending order (e.g. ``[2008, 2009, 2010]``).
    """
    return _list_available_years()


@_make_tool
def get_movements_for_year_tool(year: int) -> List[Dict]:
    """Retrieve every warranty-reserve movement recorded for *year*.

    Args:
        year (int): The fiscal year you are interested in (e.g. ``2009``).

    Returns:
        List[Dict]: A list whose elements each contain the keys
        ``sequence``, ``movement_type`` and ``amount``.  The list is ordered by
        the *sequence* column so the caller can replay the movements
        chronologically.
    """
    return _get_movements_for_year(year)


@_make_tool
def filter_movements_by_type_tool(movements: List[Dict], movement_type: str) -> List[float]:
    """Filter *movements* so that only items of the desired type remain.

    Args:
        movements (List[Dict]): A movement list as returned by
            :pyfunc:`get_movements_for_year_tool`.
        movement_type (str): The ``movement_type`` you want to keep (e.g.
            ``"balance_end"`` or ``"warranty_expense"``).

    Returns:
        List[float]: The *amount* values (floats) that match the requested
        ``movement_type``.  The list can be empty if no such movements exist.
    """
    return _filter_movements_by_type(movements, movement_type)


@_make_tool
def calculate_absolute_change_tool(old_value: float, new_value: float) -> float:
    """Compute the arithmetic difference *new_value − old_value*.

    Args:
        old_value (float): The starting value.
        new_value (float): The value at the end of the period.

    Returns:
        float: The absolute change (can be negative).
    """
    return _calculate_absolute_change(old_value, new_value)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): The starting value.
        new_value (float): The ending value.

    Returns:
        float: Percentage change expressed as a plain number – e.g. ``42.0``
        represents 42 %.
    """
    return _calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal solution    #
###############################################################################

@_make_tool
def list_product_lines_tool() -> List[str]:
    """Return the names of all product lines stored in the database.

    Returns:
        List[str]: Product-line names sorted alphabetically.
    """
    return _list_product_lines()


@_make_tool
def get_total_claims_for_product_line_year_tool(product_line: str, year: int) -> Optional[float]:
    """Return the aggregate claim amount for *product_line* in *year*.

    Args:
        product_line (str): A product-line name as returned by
            :pyfunc:`list_product_lines_tool` (e.g. ``"Engines"``).
        year (int): Fiscal year you wish to inspect (e.g. ``2010``).

    Returns:
        Optional[float]: The summed claim amount (USD).  ``None`` is returned
        if the combination of *product_line* and *year* has no matching rows.
    """
    return _get_total_claims_for_product_line_year(product_line, year)


@_make_tool
def count_unresolved_claims_tool(year: int) -> int:
    """Count how many warranty claims remain unresolved for *year*.

    Args:
        year (int): The fiscal year of interest.

    Returns:
        int: Number of unresolved warranty claims recorded for *year*.
    """
    return _count_unresolved_claims(year)


# ---------------------------------------------------------------------------
# Registry consumed by `agent_runner.py`                                     
# ---------------------------------------------------------------------------
TOOLS = [
    list_available_years_tool,
    get_movements_for_year_tool,
    filter_movements_by_type_tool,
    calculate_absolute_change_tool,
    calculate_percentage_change_tool,
    list_product_lines_tool,
    get_total_claims_for_product_line_year_tool,
    count_unresolved_claims_tool,
]
