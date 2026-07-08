from __future__ import annotations

"""tool_proxy.py

Expose the augmented finance-domain helpers as *smolagents* Tool objects so
that ``agent_runner.py`` (or any other user script) can import a single
``TOOLS`` list and immediately obtain the full tool-kit.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    lookup_category_id,
    get_reported_commitment_amount,
    snap_down_to_quarter_million,
    get_home_equity_share_pct,
    apply_percentage,
    round_to_single_decimal,
    list_commitment_categories,
    get_average_reported_commitment,
)

###############################################################################
# Core path tools (needed to solve the target question)                      #
###############################################################################

@_make_tool
def lookup_category_id_tool(category_name: str) -> Optional[int]:
    """Return the internal primary-key identifier for a commitment category.

    Args:
        category_name: Case-insensitive commitment category name (e.g. "consumer").
    Returns:
        The integer ID used in the database table, or ``None`` if not found.
    """
    return lookup_category_id(category_name)


@_make_tool
def get_reported_commitment_amount_tool(category: str, year: int) -> Optional[float]:
    """Fetch the publicly reported (whole-million rounded) amount.

    Args:
        category: Commitment category (case-insensitive).
        year: Fiscal year (e.g. 2007).
    Returns:
        The amount in millions of USD, or ``None`` if absent.
    """
    return get_reported_commitment_amount(category, year)


@_make_tool
def snap_down_to_quarter_million_tool(value: float) -> float:
    """Snap *value* down to the nearest 0.25-million increment.

    Args:
        value: Whole-million figure straight from the disclosure.
    Returns:
        The unique quarter-million amount that would round back to *value*.
    """
    return snap_down_to_quarter_million(value)


@_make_tool
def get_home_equity_share_pct_tool() -> float:
    """Return the percentage share for consumer home-equity lines (80 %).

    Args:
    Returns:
        80.0 — the disclosed share percentage.
    """
    return get_home_equity_share_pct()


@_make_tool
def apply_percentage_tool(value: float, pct: float) -> float:
    """Calculate *pct* percent of *value*.

    Args:
        value: Base amount.
        pct: Percentage to apply (e.g. 80 for 80 %).
    Returns:
        The computed amount ``value * (pct / 100)``.
    """
    return apply_percentage(value, pct)


@_make_tool
def round_to_single_decimal_tool(value: float) -> float:
    """Round *value* to one decimal place using standard rounding.

    Args:
        value: Number to round.
    Returns:
        Rounded number with one digit after the decimal point.
    """
    return round_to_single_decimal(value)

###############################################################################
# Supplementary / distractor tools                                           #
###############################################################################

@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return an alphabetised list of commitment categories present in the DB.

    Args:
    Returns:
        List of category names.
    """
    return list_commitment_categories()


@_make_tool
def get_average_reported_commitment_tool(category: str, start_year: int, end_year: int) -> Optional[float]:
    """Return the average reported commitment for *category* over a year range.

    Args:
        category: Commitment category to average.
        start_year: First fiscal year in the inclusive range.
        end_year: Last fiscal year in the inclusive range.
    Returns:
        Arithmetic mean of reported amounts, or ``None`` if no observations.
    """
    return get_average_reported_commitment(category, start_year, end_year)


###############################################################################
# Public export expected by agent_runner.py                                  #
###############################################################################

TOOLS: List = [
    lookup_category_id_tool,
    get_reported_commitment_amount_tool,
    snap_down_to_quarter_million_tool,
    get_home_equity_share_pct_tool,
    apply_percentage_tool,
    round_to_single_decimal_tool,
    # extras / distractors
    list_commitment_categories_tool,
    get_average_reported_commitment_tool,
]
