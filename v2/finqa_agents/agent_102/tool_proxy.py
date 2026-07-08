from __future__ import annotations

"""tool_proxy.py

This module exposes the exact same higher-level helper functions that live in
`tools_augmented.py`, but wrapped with the `@tool` decorator supplied by the
*smolagents* library so that they can be consumed by a `ToolCallingAgent`.

The agent-runner script simply does:

    from tool_proxy import TOOLS

and passes that list into the agent constructor, therefore **all** wrappers are
exported via the list variable `TOOLS` at the bottom of this file.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Underlying business-logic functions (imported from the shared helper module)
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_fiscal_year_id,
    fetch_obligation_category_id,
    fetch_obligation_amount,
    compute_percentage_increase,
    list_obligation_categories,
    list_available_years,
    get_total_obligations_for_year,
    get_top_debt_years,
    get_random_irrelevant_fact,
)

###############################################################################
# Core tools – required to solve the main task                                #
###############################################################################

@_make_tool
def fetch_fiscal_year_id_tool(year: int) -> int:
    """Return the internal surrogate key (``year_id``) for *year*.

    Args:
        year: Calendar year such as ``2009``.

    Returns:
        Primary-key identifier used in the database for *year*.
    """
    return fetch_fiscal_year_id(year)


@_make_tool
def fetch_obligation_category_id_tool(category_name: str) -> int:
    """Return the internal surrogate key (``category_id``) for *category_name*.

    Args:
        category_name: Obligation category name, e.g. ``"operating lease obligations"``.

    Returns:
        Primary-key identifier for the supplied *category_name*.
    """
    return fetch_obligation_category_id(category_name)


@_make_tool
def fetch_obligation_amount_tool(year_id: int, category_id: int) -> float:
    """Return the obligation amount (in **millions** of USD) for the given IDs.

    Args:
        year_id: Identifier obtained from ``fetch_fiscal_year_id``.
        category_id: Identifier obtained from ``fetch_obligation_category_id``.

    Returns:
        Amount expressed in millions of US dollars.
    """
    return fetch_obligation_amount(year_id, category_id)


@_make_tool
def compute_percentage_increase_tool(old_amount: float, new_amount: float) -> float:
    """Compute the percent change from *old_amount* to *new_amount*.

    Args:
        old_amount: Starting figure (denominator).
        new_amount: Ending figure (numerator).

    Returns:
        Percentage increase (float, not formatted).
    """
    return compute_percentage_increase(old_amount, new_amount)

###############################################################################
# Supplementary / distraction tools – not essential for the optimal answer   #
###############################################################################

@_make_tool
def list_obligation_categories_tool() -> List[str]:
    """List every obligation category stored in the synthetic database.

    Returns:
        Alphabetically sorted list of category names.
    """
    return list_obligation_categories()


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the database (ascending order)."""
    return list_available_years()


@_make_tool
def get_total_obligations_for_year_tool(year: int) -> float:
    """Return the **total** contractual-obligation amount for *year*.

    Args:
        year: Calendar year, e.g. ``2010``.

    Returns:
        Sum across all obligation categories (millions USD).
    """
    return get_total_obligations_for_year(year)


@_make_tool
def get_top_debt_years_tool(top_n: int = 3) -> List[Tuple[int, float]]:
    """Return the *top_n* years with the highest long-term-debt obligations.

    Args:
        top_n: Number of years to return (default 3).

    Returns:
        List of ``(year, amount_million)`` tuples ordered by descending amount.
    """
    return get_top_debt_years(top_n)


@_make_tool
def get_random_irrelevant_fact_tool() -> str:
    """Return a random fun fact that is **completely unrelated** to the numbers."""
    return get_random_irrelevant_fact()

###############################################################################
# Public export expected by `agent_runner.py`                                 #
###############################################################################

TOOLS = [
    # Core tools
    fetch_fiscal_year_id_tool,
    fetch_obligation_category_id_tool,
    fetch_obligation_amount_tool,
    compute_percentage_increase_tool,
    # Supplementary tools
    list_obligation_categories_tool,
    list_available_years_tool,
    get_total_obligations_for_year_tool,
    get_top_debt_years_tool,
    get_random_irrelevant_fact_tool,
]

__all__ = ["TOOLS"]