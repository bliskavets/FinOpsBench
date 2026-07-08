from __future__ import annotations

"""tool_proxy.py

This module re-exports the domain-specific helpers from `tools_augmented.py`
wrapped with HuggingFace *smolagents* `@tool` decorator so they can be passed
straight into a `ToolCallingAgent` (see `agent_runner.py`).

Every docstring follows the simple Google-style format that *smolagents* parses
("Args:" / "Returns:") so JSON schemas can be generated without error.
"""

from typing import List

# ---------------------------------------------------------------------------
# Core business logic (already implemented in the toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_name,
    get_value_for_year_and_category,
    average_two_numbers,
    list_available_categories,
    get_interest_income,
    get_random_footnote,
)

# Decorator that converts a plain function into a *smolagents* Tool object
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# 🛠️  Primary tools – required for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_category_id_by_name_tool(name: str) -> int:
    """Return the internal *category_id* for a financial category.

    Args:
        name: Exact text of the category label (e.g., "Noninterest Income").

    Returns:
        Integer identifier used within the database for *name*.
    """
    return get_category_id_by_name(name)


@_make_tool
def get_value_for_year_and_category_tool(year: int, category_id: int) -> float:
    """Return the reported amount (in **billions**) for a year & category.

    Args:
        year: Fiscal year of interest (e.g., 2009).
        category_id: ID obtained from `get_category_id_by_name_tool`.

    Returns:
        Numeric value in billions corresponding to the `(year, category)` pair.
    """
    return get_value_for_year_and_category(year, category_id)


@_make_tool
def average_two_numbers_tool(first: float, second: float) -> float:
    """Compute the arithmetic mean of two numbers.

    Args:
        first: First numeric operand.
        second: Second numeric operand.

    Returns:
        The value `(first + second) / 2`.
    """
    return average_two_numbers(first, second)

# ---------------------------------------------------------------------------
# 🛠️  Supplementary / distraction tools – not strictly needed, but exposed
# ---------------------------------------------------------------------------

@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return all category labels present in the database.

    Args:
        None

    Returns:
        Alphabetically-sorted list with the textual names of every category.
    """
    return list_available_categories()


@_make_tool
def get_interest_income_tool(year: int) -> float:
    """Return *Interest Income* for the supplied fiscal year (distractor).

    Args:
        year: Fiscal year (e.g., 2010).

    Returns:
        Interest Income amount expressed in billions.
    """
    return get_interest_income(year)


@_make_tool
def get_random_footnote_tool(year: int) -> str:
    """Fetch a random descriptive footnote for the given year (pure noise).

    Args:
        year: Fiscal year for which a footnote should be retrieved.

    Returns:
        A randomly-selected footnote string.
    """
    return get_random_footnote(year)

# ---------------------------------------------------------------------------
# Public list consumed by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    get_category_id_by_name_tool,
    get_value_for_year_and_category_tool,
    average_two_numbers_tool,
    list_available_categories_tool,
    get_interest_income_tool,
    get_random_footnote_tool,
]
