from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the domain-specific helpers defined in *tools_augmented.py* as
SmolAgent-compatible tools.  Each wrapper is decorated with
`@smolagents.tools.tool`, which turns a plain Python function into an object
carrying a JSON schema that HuggingFace *smolagents* can invoke.  The wrapped
functions are suffixed with ``_tool`` so the intent is obvious and name
collisions with the underlying helpers are avoided.

Finally, we gather all tool objects into the list ``TOOLS``; this is what
`agent_runner.py` imports when constructing the agent.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_investment_categories,
    list_snapshot_dates,
    get_balance_on_date,
    get_first_and_last_dates_for_year,
    compute_percentage_change,
    get_average_balance_for_year,
    get_random_finance_tip,
)

###############################################################################
# Core tools required to answer the Level-3 percentage-change question        #
###############################################################################


@_make_tool
def list_investment_categories_tool() -> List[str]:
    """Return the names of every investment category stored in the database.

    Returns:
        A list of category names (e.g., ["level 1", "level 2", "level 3", …]).
    """

    return list_investment_categories()


@_make_tool
def list_snapshot_dates_tool(category: str) -> List[str]:
    """List all snapshot dates available for a given investment category.

    Args:
        category: The investment category whose snapshot dates you wish to
            inspect (e.g., "level 3").

    Returns:
        A chronologically sorted list of ISO dates in YYYY-MM-DD format.
    """

    return list_snapshot_dates(category)


@_make_tool
def get_balance_on_date_tool(category: str, date: str) -> float:
    """Retrieve the balance for *category* on a single calendar date.

    Args:
        category: Investment category to query (e.g., "level 3").
        date:     ISO-formatted date string such as "2018-12-31".

    Returns:
        The numeric balance for the requested category on that date.
    """

    return get_balance_on_date(category, date)


@_make_tool
def get_first_and_last_dates_for_year_tool(category: str, year: int) -> Tuple[str, str]:
    """Return the earliest and latest snapshot dates for *category* in *year*.

    Args:
        category: Investment category name (e.g., "level 3").
        year:     Four-digit calendar year, for example ``2018``.

    Returns:
        A tuple ``(first_date, last_date)``, each an ISO date string.
    """

    return get_first_and_last_dates_for_year(category, year)


@_make_tool
def compute_percentage_change_tool(start_balance: float, end_balance: float) -> float:
    """Compute the percentage change from *start_balance* to *end_balance*.

    Args:
        start_balance: Opening balance.
        end_balance:   Closing balance.

    Returns:
        Percentage change expressed as a float; negative implies a decrease.
    """

    return compute_percentage_change(start_balance, end_balance)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution  #
###############################################################################


@_make_tool
def get_average_balance_for_year_tool(category: str, year: int) -> float:
    """Return the arithmetic mean balance for *category* across an entire year.

    Args:
        category: Investment category name.
        year:     Four-digit calendar year.

    Returns:
        The average (mean) balance for that category-year.
    """

    return get_average_balance_for_year(category, year)


@_make_tool
def get_random_finance_tip_tool() -> str:
    """Return a random, general finance tip (pure distraction)."""

    return get_random_finance_tip()

###############################################################################
# Export the tool objects so agent_runner.py can import them                  #
###############################################################################

TOOLS = [
    list_investment_categories_tool,
    list_snapshot_dates_tool,
    get_balance_on_date_tool,
    get_first_and_last_dates_for_year_tool,
    compute_percentage_change_tool,
    get_average_balance_for_year_tool,
    get_random_finance_tip_tool,
]