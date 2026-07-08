from __future__ import annotations

"""Tool proxy
~~~~~~~~~~~~~~~~
This module exposes the exact same tools implemented in *tools_augmented.py*
under the @_make_tool decorator so that the **smolagents** runtime (used by
`agent_runner.py`) can discover and invoke them.  The public surface of this
module is a single list – ``TOOLS`` – which contains all decorated tool
functions in the order we want to register them with the agent.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_share_categories as _list_share_categories,
    get_category_id as _get_category_id,
    fetch_year_end_balance as _fetch_year_end_balance,
    compute_balance_change as _compute_balance_change,
    total_granted_shares_for_year as _total_granted_shares_for_year,
    list_years_available as _list_years_available,
)

###############################################################################
# Wrappers – each is decorated so *smolagents* can recognise it as a tool.     #
###############################################################################


@_make_tool
def list_share_categories() -> List[str]:
    """Return the names of all share categories tracked in the database."""
    return _list_share_categories()


@_make_tool
def get_category_id(category_name: str) -> int:
    """Translate a category name (case-insensitive) to its internal identifier.

    Args:
        category_name: Human-readable share-category label.
    Returns:
        The integer ``category_id`` used inside the DB.
    """
    return _get_category_id(category_name)


@_make_tool
def fetch_year_end_balance(category_id: int, year: int) -> int:
    """Get the December-31 balance (in thousands of shares) for a category/year.

    Args:
        category_id: Numeric identifier obtained via ``get_category_id``.
        year: Calendar year (e.g. 2014).
    Returns:
        Balance in *thousands* of shares.
    """
    return _fetch_year_end_balance(category_id, year)


@_make_tool
def compute_balance_change(category_name: str, start_year: int, end_year: int) -> int:
    """Convenience helper – net change between two year-end balances.

    Args:
        category_name: Human-readable share-category label.
        start_year: First year (the 31-Dec balance acts as the minuend).
        end_year: Second year (the 31-Dec balance acts as the subtrahend).
    Returns:
        ``end_year − start_year`` expressed in thousands of shares.
    """
    return _compute_balance_change(category_name, start_year, end_year)


# The following two tools are *distractors* – not required for the optimal plan
# but included to mirror the full toolset provided by the environment.


@_make_tool
def total_granted_shares_for_year(category_name: str, year: int) -> int:
    """Return the total shares granted (thousands) during a given year.

    Args:
        category_name: Share category of interest.
        year: Calendar year.
    Returns:
        Granted shares in thousands (synthetic/noisy data).
    """
    return _total_granted_shares_for_year(category_name, year)


@_make_tool
def list_years_available() -> List[int]:
    """Return all calendar years present in the synthetic database."""
    return _list_years_available()


# ---------------------------------------------------------------------------
# Public registration list expected by `agent_runner.py`
# ---------------------------------------------------------------------------

TOOLS = [
    list_share_categories,
    get_category_id,
    fetch_year_end_balance,
    compute_balance_change,
    total_granted_shares_for_year,  # distractor
    list_years_available,           # distractor
]