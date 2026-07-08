from __future__ import annotations

"""tool_proxy.py

This module exposes the *exact* set of high-level helper functions defined in
`tools_augmented.py` as *smolagents* compatible tools.  The `agent_runner.py`
script simply does:

    from tool_proxy import TOOLS

and feeds this list straight into `ToolCallingAgent`.  Therefore **every**
function wrapped here must correspond, one-to-one, to a callable that can solve
(or distract from) the contractual-obligations task.
"""

from typing import List, Tuple, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the underlying business-logic helpers
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_obligation_categories,
    find_category_name_by_keyword,
    get_total_for_category,
    list_all_totals_for_type,
    calculate_percentage,
    fetch_share_repurchase_cost,  # distractor
    list_acquisitions,            # distractor
)

# ---------------------------------------------------------------------------
# Thin wrappers – expose each helper as an @_make_tool decorated function.
# Every docstring fully documents parameters & return types so that the LLM
# sees explicit schemas.
# ---------------------------------------------------------------------------

@_make_tool
def list_obligation_categories_tool(obligation_type: str = "contractual") -> List[str]:
    """Return all obligation-category names of *obligation_type*.

    Args:
        obligation_type: Which obligation type to filter by (e.g. "contractual").

    Returns:
        List of category names (case preserved) belonging to the specified type.
    """
    return list_obligation_categories(obligation_type)


@_make_tool
def find_category_name_by_keyword_tool(keyword: str, obligation_type: str = "contractual") -> str:
    """Return the first category name that contains *keyword* (case-insensitive).

    Args:
        keyword: Sub-string to look for within category names.
        obligation_type: Obligation type to search (default "contractual").

    Returns:
        Exact category name string that matches the criterion.
    """
    return find_category_name_by_keyword(keyword, obligation_type)


@_make_tool
def get_total_for_category_tool(category_name: str) -> float:
    """Fetch the *total* dollar amount (in millions) for *category_name*.

    Args:
        category_name: Exact obligation category name as stored in the DB.

    Returns:
        Total amount, millions of USD, as a float.
    """
    return get_total_for_category(category_name)


@_make_tool
def list_all_totals_for_type_tool(obligation_type: str = "contractual") -> List[float]:
    """Return the numeric *total* for every category of the given type.

    Args:
        obligation_type: Obligation type to filter on (e.g. "contractual").

    Returns:
        List of totals (floats) for each category in millions of USD.
    """
    return list_all_totals_for_type(obligation_type)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, round_to: int = 0) -> str:
    """Compute (part / whole × 100) formatted as a percentage string.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        round_to: Decimal places to round to (0 gives nearest integer).

    Returns:
        Percentage string such as "11%" or "11.3%".
    """
    return calculate_percentage(part, whole, round_to)


# ------------------------ Distractor / auxiliary tools ----------------------

@_make_tool
def fetch_share_repurchase_cost_tool(year: int) -> float:
    """Return the total share-repurchase cost (millions USD) for *year*.

    Args:
        year: Fiscal year of interest (e.g. 2016).

    Returns:
        Cost in millions of dollars.
    """
    return fetch_share_repurchase_cost(year)


@_make_tool
def list_acquisitions_tool() -> List[Tuple[int, str, float]]:
    """List all recorded acquisitions.

    Returns:
        Tuples of (year, target_name, price_in_millions).
    """
    return list_acquisitions()


# ---------------------------------------------------------------------------
# Public list consumed by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_obligation_categories_tool,
    find_category_name_by_keyword_tool,
    get_total_for_category_tool,
    list_all_totals_for_type_tool,
    calculate_percentage_tool,
    # Distractors
    fetch_share_repurchase_cost_tool,
    list_acquisitions_tool,
]
