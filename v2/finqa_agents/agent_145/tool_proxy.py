from __future__ import annotations

"""
tool_proxy.py
-------------
Expose the helper functions from *tools_augmented.py* as *smolagents* tools.
Each wrapper is decorated with `@smolagents.tools.tool`, whose decorator
parses the function **signature *and* the docstring** to build a JSON schema.
Therefore every parameter *must* be documented in the docstring ‑ otherwise
`smoilagents` will raise a `DocstringParsingException`.

The list `TOOLS` is what `agent_runner.py` imports and feeds into
`ToolCallingAgent`.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the real business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_asset_classes_by_category,
    get_asset_amount,
    sum_category_assets,
    calculate_percentage,
    get_asset_category,
    total_assets_under_supervision,
)

###############################################################################
# One thin wrapper per helper – **all docstrings follow Google-style** so that
# smolagents can successfully auto-generate JSON schemas.
###############################################################################


@_make_tool
def list_all_categories_tool() -> List[str]:
    """Return every distinct asset-class *category* stored in the database.

    Args:
        None
    Returns:
        A list of category labels such as ``["liquidity", "long_term", ...]``.
    """

    return list_all_categories()


@_make_tool
def list_asset_classes_by_category_tool(category: str) -> List[str]:
    """List the asset-class names that fall under a given *category*.

    Args:
        category: Category label (case-insensitive) – for example ``"long_term"``
            or ``"liquidity"``.
    Returns:
        A list of asset-class names that belong to the specified category.
    """

    return list_asset_classes_by_category(category)


@_make_tool
def get_asset_amount_tool(asset_class_name: str, year: int) -> Optional[float]:
    """Fetch AUS (in billions of USD) for one asset class and year.

    Args:
        asset_class_name: Exact asset-class name (e.g. ``"Fixed Income"``).
        year: Calendar year – e.g. ``2016``.
    Returns:
        The AUS amount in *billions* or ``None`` if no data exists.
    """

    return get_asset_amount(asset_class_name, year)


@_make_tool
def sum_category_assets_tool(category: str, year: int) -> Optional[float]:
    """Aggregate AUS across all asset classes that belong to *category*.

    Args:
        category: Category label such as ``"long_term"``.
        year: Calendar year of interest.
    Returns:
        Sum of AUS (billions) for that category & year, or ``None`` when the
        combination is absent in the database.
    """

    return sum_category_assets(category, year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 0) -> str:
    """Express *part / whole* as a percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).
        precision: Number of decimal places to keep. ``0`` rounds to an integer.
    Returns:
        A human-readable percentage string, e.g. ``"59%"`` or ``"58.83%"``.
    """

    return calculate_percentage(part, whole, precision)


@_make_tool
def get_asset_category_tool(asset_class_name: str) -> Optional[str]:
    """Reveal the category for a single asset class.

    Args:
        asset_class_name: Name of the asset class (e.g. ``"Equity"``).
    Returns:
        The category label such as ``"long_term"`` or ``None`` if unknown.
    """

    return get_asset_category(asset_class_name)


@_make_tool
def total_assets_under_supervision_tool(year: int) -> Optional[float]:
    """Return AUS summed across *all* categories for the specified year.

    Args:
        year: Calendar year of interest.
    Returns:
        Total AUS (billions) for *all* asset classes in that year, or ``None``
        if no records exist.
    """

    return total_assets_under_supervision(year)


# ---------------------------------------------------------------------------
# Public toolbox list
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_categories_tool,
    list_asset_classes_by_category_tool,
    get_asset_amount_tool,
    sum_category_assets_tool,
    calculate_percentage_tool,
    get_asset_category_tool,
    total_assets_under_supervision_tool,
]
