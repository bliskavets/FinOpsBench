from __future__ import annotations

"""Proxy module that exposes *smolagents*-compatible tool wrappers.

The functions here are very thin wrappers around the real helper functions
implemented inside ``tools_augmented.py``.  They only exist so that the
``agent_runner.py`` script can import a single list named ``TOOLS`` that
collects every callable tool the agent is allowed to use.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *actual* business-logic helpers we want to expose
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_accounts,
    list_account_ids_by_category,
    get_account_name,
    get_year_end_balance,
    sum_balances_for_account_ids,
    list_available_years,
    get_random_revenue_figure,
)

# ---------------------------------------------------------------------------
# Wrapper functions – the @tool decorator turns them into smolagents tools
# ---------------------------------------------------------------------------


@_make_tool
def list_all_accounts_tool() -> List[Tuple[int, str, str]]:  # type: ignore[type-arg]
    """Return a list of **all** accounts stored in the finance database.

    Returns:
        A list of tuples ``(account_id, name, category)`` sorted by
        ``account_id``.
    """

    return list_all_accounts()


@_make_tool
def list_account_ids_by_category_tool(category: str) -> List[int]:
    """Return the ``account_id`` values for every account belonging to *category*.

    Args:
        category: Logical grouping such as ``"interest_penalty_liability"``.

    Returns:
        List of integer IDs.
    """

    return list_account_ids_by_category(category)


@_make_tool
def get_account_name_tool(account_id: int) -> str:
    """Return the human-readable name corresponding to *account_id*.

    Args:
        account_id: Primary-key identifier from the ``accounts`` table.

    Returns:
        Descriptive account name.
    """

    return get_account_name(account_id)


@_make_tool
def get_year_end_balance_tool(account_id: int, year: int) -> float:
    """Return the December-31 balance (in millions USD) for the given account.

    Args:
        account_id: Numeric account identifier.
        year: Calendar year of interest (e.g. 2017).

    Returns:
        Year-end balance expressed in millions of U.S. dollars.
    """

    return get_year_end_balance(account_id, year)


@_make_tool
def sum_balances_for_account_ids_tool(account_ids: List[int], year: int) -> float:
    """Return the aggregate December-31 balance for multiple accounts.

    Args:
        account_ids: Collection of account IDs to aggregate.
        year: Calendar year.

    Returns:
        Sum of balances (millions USD) across the supplied accounts.
    """

    return sum_balances_for_account_ids(account_ids, year)


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return every calendar year for which *any* balances exist in the DB."""

    return list_available_years()


@_make_tool
def get_random_revenue_figure_tool(year: int) -> Optional[float]:
    """Return one revenue figure for *year* (mostly a distraction).

    Args:
        year: Calendar year.

    Returns:
        Revenue figure in millions, or ``None`` when unavailable.
    """

    return get_random_revenue_figure(year)

# ---------------------------------------------------------------------------
# Public list consumed by ``agent_runner.py``
# ---------------------------------------------------------------------------

TOOLS = [
    list_all_accounts_tool,
    list_account_ids_by_category_tool,
    get_account_name_tool,
    get_year_end_balance_tool,
    sum_balances_for_account_ids_tool,
    list_available_years_tool,
    get_random_revenue_figure_tool,
]