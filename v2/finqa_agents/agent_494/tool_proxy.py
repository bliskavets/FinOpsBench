from __future__ import annotations

"""Tool proxy file that exposes the finance-domain helpers contained in
`tools_augmented.py` to *smolagents* via the `@tool` decorator.

The list `TOOLS` is imported by `agent_runner.py` and therefore **must**
contain *callable* tool objects (functions already wrapped with
`@smolagents.tools.tool`).  Each wrapper below delegates 1-for-1 to the
underlying implementation so that no business logic is duplicated here.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level implementations (already unit-tested in their own module)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_categories,
    get_category_description,
    get_category_id,
    list_available_fiscal_years,
    get_fiscal_year_id,
    get_earnings_amount,
    compute_ratio,
    format_percentage,
)

###############################################################################
# Wrapper helpers – each one is decorated so the LLM can invoke it autonomously
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return all earnings category names in the synthetic finance DB."""

    return list_available_categories()


@_make_tool
def get_category_description_tool(category_name: str) -> str:
    """Return the plain-English description for the given category.

    Args:
        category_name: Machine-readable category identifier
                        (e.g. ``'interest_income'``).
    """

    return get_category_description(category_name)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a category name to its numeric primary-key ID.

    Args:
        category_name: Machine-readable category identifier.
    """

    return get_category_id(category_name)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """List all fiscal years stored in the finance database."""

    return list_available_fiscal_years()


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Translate a calendar year (e.g., 2010) to the DB's internal ID.

    Args:
        year: Calendar year.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_earnings_amount_tool(category_id: int, fiscal_year_id: int) -> float:
    """Return the amount (in millions USD) for a category/year pair.

    Args:
        category_id: Numeric ID obtained from ``get_category_id_tool``.
        fiscal_year_id: Numeric ID obtained from ``get_fiscal_year_id_tool``.
    """

    return get_earnings_amount(category_id, fiscal_year_id)


@_make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``(numerator / denominator) × 100`` without rounding.

    Args:
        numerator: Part value.
        denominator: Whole value (must be non-zero).
    """

    return compute_ratio(numerator, denominator)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value: Raw percentage.
        decimals: Number of digits after the decimal point.
    """

    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# The list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_categories_tool,
    get_category_description_tool,
    get_category_id_tool,
    list_available_fiscal_years_tool,
    get_fiscal_year_id_tool,
    get_earnings_amount_tool,
    compute_ratio_tool,
    format_percentage_tool,
]
