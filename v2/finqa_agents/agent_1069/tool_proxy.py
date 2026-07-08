from __future__ import annotations

"""tool_proxy.py
Expose the database helper functions found in tools_augmented.py as
*smoilagents*-compatible tools.  Each helper is wrapped with the
@smolagents.tools.tool decorator (aliased here as ``@_make_tool``) so that
smolagents can introspect the signature **and** the docstring to build the
JSON schema required for tool calling.

IMPORTANT:  The smolagents library is strict about docstrings – every argument
listed in the type-signature must be documented in an ``Args:`` section.  The
wrappers below therefore include explicit parameter descriptions to satisfy
that requirement and avoid DocstringParsingException errors.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Low-level primitives implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (  # isort: skip
    list_years_between,
    list_active_division_ids,
    list_all_expense_categories,
    get_expense_category_id,
    get_expense_amount,
    compute_total_amount,
    get_total_expense_for_division_year,  # <- intentional distractor
)

###############################################################################
# Wrapper functions – each decorated so the LLM can invoke them at runtime
###############################################################################


@_make_tool
def list_years_between_tool(start_year: int, end_year: int) -> List[int]:
    """Return consecutive calendar years between two inclusive endpoints.

    Args:
        start_year: First year of the interval (inclusive), e.g. ``2013``.
        end_year:   Last year of the interval (inclusive), e.g. ``2015``.

    Returns:
        A list of integer years from ``start_year`` up to ``end_year``.
    """

    return list_years_between(start_year, end_year)


@_make_tool
def list_active_division_ids_tool() -> List[int]:
    """Return identifiers of divisions that are currently *active*.

    Args:
        None

    Returns:
        A list of integer ``division_id`` values whose *active* flag equals ``1``.
    """

    return list_active_division_ids()


@_make_tool
def list_all_expense_categories_tool() -> Dict[int, str]:
    """Return a mapping of every expense-category id to its name.

    Args:
        None

    Returns:
        Dictionary keyed by ``category_id`` with values equal to the category
        names (e.g., ``{"1": "Depreciation"}``).
    """

    return list_all_expense_categories()


@_make_tool
def get_expense_category_id_tool(category_name: str) -> int:
    """Return the id that corresponds to a given expense *category_name*.

    Args:
        category_name: Case-insensitive name of the expense category, for
            example ``"Depreciation"``.

    Returns:
        The integer *category_id* associated with ``category_name``.
    """

    return get_expense_category_id(category_name)


@_make_tool
def get_expense_amount_tool(division_id: int, category_id: int, year: int) -> int:
    """Return the expense amount for a given (division, category, year) triple.

    Args:
        division_id: Identifier of the division (e.g., ``1``).
        category_id: Identifier of the expense category (e.g., ``1`` for
            Depreciation).
        year:        Fiscal year as a four-digit integer, e.g. ``2014``.

    Returns:
        Expense amount expressed in *millions* of USD.
    """

    return get_expense_amount(division_id, category_id, year)


@_make_tool
def compute_total_amount_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of integer amounts.

    Args:
        amounts: A list of integers (e.g., ``[150, 200, 24]``).

    Returns:
        The sum of the supplied ``amounts`` list.
    """

    return compute_total_amount(amounts)


# ---------------------------------------------------------------------------
# Distractor / supplementary tool – not required for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_total_expense_for_division_year_tool(division_id: int, year: int) -> int:
    """Return *aggregate* (all-category) expenses for a division in a given year.

    This helper is **not** needed to correctly answer the depreciation question
    but is included to increase the action space.

    Args:
        division_id: Identifier of the division.
        year:        Fiscal year of interest.

    Returns:
        Total expenses across **all** categories (integer, millions USD).
    """

    return get_total_expense_for_division_year(division_id, year)


# ---------------------------------------------------------------------------
# Register tools – the list imported by agent_runner.py
# ---------------------------------------------------------------------------

TOOLS = [
    list_years_between_tool,
    list_active_division_ids_tool,
    list_all_expense_categories_tool,
    get_expense_category_id_tool,
    get_expense_amount_tool,
    compute_total_amount_tool,
    get_total_expense_for_division_year_tool,  # distractor
]
