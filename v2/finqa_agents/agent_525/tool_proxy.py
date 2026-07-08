from __future__ import annotations

"""tool_proxy.py – Exposes the domain helper functions in tools_augmented.py
as *smolagents*-compatible tools.  Each wrapper is decorated with
`@_make_tool`, which auto-generates the JSON schema that **smolagents** needs
at runtime.  The TOOLS list is what `agent_runner.py` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (already implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_expense_categories,
    find_category_ids_by_keyword,
    get_expense_amount,
    sum_amounts,
    calculate_percentage_change,
    get_random_other_category_ids,
)

###############################################################################
# Wrapper functions – provide rich docstrings so smolagents can parse args    #
###############################################################################


@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return every SG&A expense category name.

    Returns:
        List[str]: Alphabetically-sorted category names.
    """

    return list_all_expense_categories()


@_make_tool
def find_category_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Find category IDs whose *name* contains the supplied keyword.

    Args:
        keyword (str): Case-insensitive substring to search for (e.g.,
            "rent expense").

    Returns:
        List[int]: Matching category IDs ordered by ID.
    """

    return find_category_ids_by_keyword(keyword)


@_make_tool
def get_expense_amount_tool(year: int, category_id: int) -> float:
    """Retrieve the SG&A amount (in millions USD) for a year / category.

    Args:
        year (int): Fiscal year of interest, e.g. **2014**.
        category_id (int): Primary-key ID of the expense category.

    Returns:
        float: Expense amount expressed in millions of U.S. dollars.
    """

    return get_expense_amount(year, category_id)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Sum together a list of monetary amounts.

    Args:
        amounts (List[float]): Individual amounts (in millions USD) to be
            added together.

    Returns:
        float: Total of *amounts* (in millions USD).
    """

    return sum_amounts(amounts)


@_make_tool
def calculate_percentage_change_tool(previous_amount: float, new_amount: float) -> float:
    """Compute the percentage change from *previous_amount* to *new_amount*.

    Args:
        previous_amount (float): Baseline amount – denominator (millions USD).
        new_amount (float): New amount – numerator component (millions USD).

    Returns:
        float: Percent change (unrounded, might be fractional).
    """

    return calculate_percentage_change(previous_amount, new_amount)


@_make_tool
def get_random_other_category_ids_tool(sample_size: int = 2) -> List[int]:
    """Return a random selection of non-rent SG&A category IDs (decoy tool).

    Args:
        sample_size (int, optional): Number of IDs to return. Defaults to **2**.

    Returns:
        List[int]: Random category IDs unrelated to rent expense.
    """

    return get_random_other_category_ids(sample_size)


# ---------------------------------------------------------------------------
# Public registry imported by agent_runner.py                                #
# ---------------------------------------------------------------------------
TOOLS = [
    list_all_expense_categories_tool,
    find_category_ids_by_keyword_tool,
    get_expense_amount_tool,
    sum_amounts_tool,
    calculate_percentage_change_tool,
    get_random_other_category_ids_tool,  # decoy
]
