from __future__ import annotations

"""tool_proxy.py – Bridge module that exposes *decorated* functions for
smolagents so that ``agent_runner.py`` can import a TOOLS list ready for use.

Each exported tool is a very thin wrapper around the core logic implemented in
``tools_augmented.py`` – the only purpose of the wrapper is to attach the
``@_make_tool`` decorator so that *smolagents* can automatically generate the
JSON schema required for function-calling LLMs.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying implementation (business logic)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_expense_categories,
    is_rental_category,
    get_expense_amount,
    get_total_rental_expense,
    rental_expense_change,
    percentage_change,
    get_revenue,
    get_capex,
)

###############################################################################
# Tool wrappers – each one simply forwards to the actual implementation
###############################################################################


@_make_tool
def list_expense_categories_tool(rental_only: Optional[bool] = None) -> List[str]:
    """Return the names of expense categories.

    Args:
        rental_only: Controls which categories are returned.
            • True   – only categories flagged as rental‐related.
            • False  – only *non-rental* categories.
            • None   – all categories (default).

    Returns:
        A list of category names sorted alphabetically.
    """
    return list_expense_categories(rental_only)


@_make_tool
def is_rental_category_tool(category_name: str) -> Optional[bool]:
    """Check whether *category_name* is rental-related.

    Args:
        category_name: Exact expense-category name to inspect.

    Returns:
        • True   – category exists and *is* rental-related.
        • False  – category exists and is *not* rental-related.
        • None   – the supplied category name does not exist in the DB.
    """
    return is_rental_category(category_name)


@_make_tool
def get_expense_amount_tool(year: int, category_name: str) -> Optional[float]:
    """Look up the amount booked for *category_name* in *year*.

    Args:
        year: Fiscal year (e.g., 2017).
        category_name: Exact category name as stored in the DB.

    Returns:
        Amount (millions USD) or ``None`` if the (year, category) pair is absent.
    """
    return get_expense_amount(year, category_name)


@_make_tool
def get_total_rental_expense_tool(year: int) -> Optional[float]:
    """Retrieve the *total* rental expense for *year* (millions USD).

    Args:
        year: Fiscal year of interest (e.g., 2016).

    Returns:
        Total rental expense in millions, or ``None`` if no data.
    """
    return get_total_rental_expense(year)


@_make_tool
def rental_expense_change_tool(year_start: int, year_end: int) -> Optional[float]:
    """Compute the percentage change in rental expenses between two years.

    Args:
        year_start: Base year (denominator of %-change formula).
        year_end:   Comparison year (numerator).

    Returns:
        Percentage change, or ``None`` if either year is missing.
    """
    return rental_expense_change(year_start, year_end)


@_make_tool
def percentage_change_tool(from_value: float, to_value: float) -> float:
    """Generic percentage-change helper.

    Args:
        from_value: Starting value (denominator).
        to_value:   Ending value (numerator).

    Returns:
        Percentage change computed as ``(to_value − from_value) / from_value × 100``.
    """
    return percentage_change(from_value, to_value)


# -------------------------- distraction / decoy tools -------------------------

@_make_tool
def get_revenue_tool(year: int) -> Optional[float]:
    """Return the company revenue for *year* (billions USD).

    Args:
        year: Fiscal year.

    Returns:
        Revenue in billions USD, or ``None`` if year not found.
    """
    return get_revenue(year)


@_make_tool
def get_capex_tool(year: int) -> Optional[float]:
    """Return capital expenditures for *year* (millions USD).

    Args:
        year: Fiscal year.

    Returns:
        Cap-ex in millions USD, or ``None`` if year not found.
    """
    return get_capex(year)


###############################################################################
# Master list expected by agent_runner.py
###############################################################################

TOOLS = [
    list_expense_categories_tool,
    is_rental_category_tool,
    get_expense_amount_tool,
    get_total_rental_expense_tool,
    rental_expense_change_tool,
    percentage_change_tool,
    get_revenue_tool,   # decoy
    get_capex_tool,     # decoy
]
