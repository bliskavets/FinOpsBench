from __future__ import annotations

"""tool_proxy.py
A lightweight proxy that exposes every public function from *tools_augmented.py*
as a *_smolagents* tool so that `agent_runner.py` can import and use them.

Only thin wrappers are added – all heavy-lifting lives in *tools_augmented.py*.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying domain logic                                                     |
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_commitment_categories,
    get_commitment_amount,
    convert_amount,
    numeric_difference,
    get_total_commitments_all_categories,
    get_random_financial_fact,
)

###############################################################################
# Tool wrappers – decorated so *smolagents* can auto-generate JSON schemas    #
###############################################################################


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years contained in the commitments database.

    Args:
        None
    Returns:
        A list of integer years, sorted ascending.
    """
    return list_available_years()


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return every commitment-category name present in the database.

    Args:
        None
    Returns:
        List of category names such as ["Commercial", "Consumer", ...].
    """
    return list_commitment_categories()


@_make_tool
def get_commitment_amount_tool(year: int, category: str, amount_type: str) -> Tuple[float, str]:
    """Fetch a specific commitment amount from the DB.

    Args:
        year: Fiscal year (e.g., 2007).
        category: Commitment category (e.g., "Commercial").
        amount_type: One of "gross", "participations", or "net".
    Returns:
        Tuple (amount, unit) where *unit* is typically "millions".
    """
    return get_commitment_amount(year, category, amount_type)


@_make_tool
def convert_amount_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* between supported units ("millions" <-> "billions").

    Args:
        amount: Numeric value to convert.
        from_unit: Source unit.
        to_unit: Target unit.
    Returns:
        Converted numeric value expressed in *to_unit*.
    """
    return convert_amount(amount, from_unit, to_unit)


@_make_tool
def numeric_difference_tool(value_new: float, value_old: float, precision: int = 1) -> float:
    """Compute *value_new − value_old* rounded to *precision* decimals.

    Args:
        value_new: Minuend.
        value_old: Subtrahend.
        precision: Decimal places (default 1).
    Returns:
        Rounded numeric difference.
    """
    return numeric_difference(value_new, value_old, precision)


# -------------------------- Supplemental / distractor -----------------------

@_make_tool
def get_total_commitments_all_categories_tool(year: int, amount_type: str = "net") -> Tuple[float, str]:
    """Return the sum of *amount_type* commitments across all categories.

    Args:
        year: Year to aggregate.
        amount_type: "gross", "participations", or "net" (default "net").
    Returns:
        Tuple (total_amount, unit).
    """
    return get_total_commitments_all_categories(year, amount_type)


@_make_tool
def get_random_financial_fact_tool() -> str:
    """Provide a random, irrelevant financial trivia fact (distractor)."""
    return get_random_financial_fact()


# ---------------------------------------------------------------------------
# Public list consumed by *agent_runner.py*                                   |
# ---------------------------------------------------------------------------

TOOLS = [
    list_available_years_tool,
    list_commitment_categories_tool,
    get_commitment_amount_tool,
    convert_amount_tool,
    numeric_difference_tool,
    get_total_commitments_all_categories_tool,
    get_random_financial_fact_tool,
]
