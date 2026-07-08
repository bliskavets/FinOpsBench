from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
This module exposes a thin, *smolagents*-compatible wrapper around every
helper function contained in ``tools_augmented.py``.  The wrappers are
registered as callable tools via the ``@_make_tool`` decorator and then
collected in the public ``TOOLS`` list which the runner script imports.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers (actual business logic lives here)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    list_income_categories,
    get_component_amount,
    get_interest_and_dividend_income_by_year_id,
    get_other_expense_net_by_year_id,
    get_total_other_income_and_expense_by_year_id,
    sum_positive_income_components,
    get_all_years,
)

###############################################################################
# ••• 1. Wrap each helper with @tool so the LLM can call it •••
###############################################################################


@_make_tool
def get_year_id_tool(year: int) -> Optional[int]:
    """Return the surrogate database identifier (``year_id``) for *year*.

    Args:
        year: Four-digit fiscal year (e.g., ``2010``).

    Returns:
        The internal integer ``year_id`` or ``None`` if the year does not
        exist in the dataset.
    """

    return get_year_id(year)


@_make_tool
def list_income_categories_tool(year_id: int) -> List[str]:
    """List every income / expense category recorded for the given *year_id*.

    Args:
        year_id: Surrogate fiscal-period identifier as returned by
            :pyfunc:`get_year_id_tool`.

    Returns:
        Alphabetically sorted list of category names present for that period.
    """

    return list_income_categories(year_id)


@_make_tool
def get_component_amount_tool(year_id: int, category_name: str) -> Optional[float]:
    """Fetch the amount (in millions USD) recorded for *category_name*.

    Args:
        year_id: Surrogate fiscal-period identifier.
        category_name: Exact (case-insensitive) name of the desired line item.

    Returns:
        The numeric amount (positive or negative) or ``None`` if missing.
    """

    return get_component_amount(year_id, category_name)


@_make_tool
def get_interest_and_dividend_income_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the *interest & dividend income* figure for *year_id*.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        Amount in millions USD or ``None`` if not available.
    """

    return get_interest_and_dividend_income_by_year_id(year_id)


@_make_tool
def get_other_expense_net_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the *other expense, net* amount (usually negative) for *year_id*.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        Amount in millions USD or ``None`` when absent.
    """

    return get_other_expense_net_by_year_id(year_id)


@_make_tool
def get_total_other_income_and_expense_by_year_id_tool(year_id: int) -> Optional[float]:
    """Return the total *other income and expense* figure for *year_id*.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        Total amount in millions USD or ``None`` if not stored in the DB.
    """

    return get_total_other_income_and_expense_by_year_id(year_id)


@_make_tool
def sum_positive_income_components_tool(year_id: int) -> float:
    """Sum all *positive* income components recorded for *year_id*.

    Args:
        year_id: Surrogate identifier for the fiscal period.

    Returns:
        Aggregate of all positive line items (millions USD).  This helper is
        mainly decorative for the current task but may be useful elsewhere.
    """

    return sum_positive_income_components(year_id)


@_make_tool
def get_all_years_tool() -> List[int]:
    """Return every fiscal year present in the database (ascending order).

    Returns:
        List of four-digit fiscal years.
    """

    return get_all_years()

###############################################################################
# ••• 2. Collect the decorated callables in the order expected by the runner •••
###############################################################################

TOOLS = [
    get_year_id_tool,
    list_income_categories_tool,
    get_component_amount_tool,
    get_interest_and_dividend_income_by_year_id_tool,
    get_other_expense_net_by_year_id_tool,
    get_total_other_income_and_expense_by_year_id_tool,
    sum_positive_income_components_tool,
    get_all_years_tool,
]
