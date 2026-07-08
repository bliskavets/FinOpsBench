from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the public helpers defined in *tools_augmented.py* to HuggingFace
**smolagents**.  Each helper is wrapped with the @_make_tool decorator so the
LLM can invoke it during reasoning.

The list `TOOLS` is what *agent_runner.py* expects to import.
"""

from typing import List, Dict, Any

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_categories,
    get_category_id_by_name,
    get_yearly_balance,
    list_years_for_category,
    get_category_metadata,
    calculate_percentage_change,
    compute_absolute_change,
    format_percentage,
)

###############################################################################
# Wrapper functions – one thin wrapper per underlying helper
###############################################################################


@_make_tool
def list_asset_categories_tool() -> List[str]:
    """Return the names of **all** asset categories stored in the database.

    Args:
        None

    Returns:
        A list containing every asset-category name, sorted alphabetically.
    """

    return list_asset_categories()


@_make_tool
def get_category_id_by_name_tool(category_name: str) -> int:
    """Translate a human-readable *category_name* to its internal numeric ID.

    Args:
        category_name: Case-insensitive asset-category label (e.g. "Level 3").

    Returns:
        Integer primary-key ID in the SQLite database for *category_name*.
    """

    return get_category_id_by_name(category_name)


@_make_tool
def get_yearly_balance_tool(category_id: int, year: int) -> float:
    """Fetch the year-end balance (USD millions) for *category_id* in *year*.

    Args:
        category_id: Numeric ID returned by ``get_category_id_by_name``.
        year:        Calendar year whose closing balance is requested
                      (e.g. 2009).

    Returns:
        Balance in *millions of USD* for the specified category / year.
    """

    return get_yearly_balance(category_id, year)


@_make_tool
def list_years_for_category_tool(category_id: int) -> List[int]:
    """List every calendar year for which balance data exist for *category_id*.

    Args:
        category_id: Numeric ID of the asset category.

    Returns:
        Sorted list of integer years available for that category.
    """

    return list_years_for_category(category_id)


@_make_tool
def get_category_metadata_tool(category_id: int) -> Dict[str, Any]:
    """Return miscellaneous metadata (mostly a distractor) for *category_id*.

    Args:
        category_id: Numeric ID of the asset category.

    Returns:
        Dictionary with keys ``inception_year``, ``is_active`` and ``notes``.
    """

    return get_category_metadata(category_id)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 1) -> float:
    """Compute percent change from *start_value* → *end_value*.

    Args:
        start_value: Beginning amount (denominator).
        end_value:   Ending amount (numerator).
        precision:   Number of decimal places to round to (default = 1).

    Returns:
        Percent change rounded to *precision* decimal places.
    """

    return calculate_percentage_change(start_value, end_value, precision)


@_make_tool
def compute_absolute_change_tool(start_value: float, end_value: float) -> float:
    """Return the absolute difference between two numeric values.

    Args:
        start_value: Beginning value.
        end_value:   Ending value.

    Returns:
        ``end_value - start_value`` expressed in the same units as inputs.
    """

    return compute_absolute_change(start_value, end_value)


@_make_tool
def format_percentage_tool(value: float) -> str:
    """Format a numeric percentage (e.g., 13.7) as a string with "%" suffix.

    Args:
        value: Numeric percentage without the symbol (e.g. 13.7).

    Returns:
        Formatted string with a trailing percent sign (e.g. "13.7%").
    """

    return format_percentage(value)


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    list_asset_categories_tool,
    get_category_id_by_name_tool,
    get_yearly_balance_tool,
    list_years_for_category_tool,
    get_category_metadata_tool,
    calculate_percentage_change_tool,
    compute_absolute_change_tool,
    format_percentage_tool,
]
