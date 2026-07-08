from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
This module exposes *smolagents*-compatible tool objects that act as a thin
wrapper around the domain-specific helpers implemented in ``tools_augmented``.
The list ``TOOLS`` is imported by ``agent_runner.py`` and must therefore
contain **all** public tools that an agent may need.
"""

from typing import List, Dict

from smolagents.tools import tool as _make_tool

import tools_augmented as _t

###############################################################################
# Core finance tools – required for the correct task
###############################################################################


@_make_tool
def list_all_canonical_indices() -> List[str]:
    """Return every canonical index / stock name stored in the database.

    Returns:
        List[str]: Sorted list of canonical names.
    """

    return _t.list_all_canonical_indices()


@_make_tool
def list_all_aliases() -> List[str]:
    """Return every known alias or ticker that maps to a canonical index / stock.

    Returns:
        List[str]: List of aliases.
    """

    return _t.list_all_aliases()


@_make_tool
def resolve_alias(alias: str) -> str:
    """Map *alias* to its canonical index/stock name.

    Args:
        alias (str): Ticker symbol or shorthand (case-insensitive).

    Returns:
        str: Canonical index / stock name.
    """

    return _t.resolve_alias(alias)


@_make_tool
def list_years_for_index(index_name: str) -> List[int]:
    """List all fiscal years for which cumulative-return data exist for an index.

    Args:
        index_name (str): Canonical name or alias.

    Returns:
        List[int]: Sorted list of years.
    """

    return _t.list_years_for_index(index_name)


@_make_tool
def get_cumulative_return(index_name: str, year: int) -> float:
    """Retrieve the cumulative total return for *index_name* in *year*.

    Args:
        index_name (str): Canonical name or alias.
        year (int): Fiscal year (e.g. 2015).

    Returns:
        float: Cumulative total return value.
    """

    return _t.get_cumulative_return(index_name, year)


@_make_tool
def list_indices_by_category(category: str) -> List[str]:
    """Return canonical indices belonging to the specified *category*.

    Args:
        category (str): Category such as "equity" or "broad_index".

    Returns:
        List[str]: Canonical names within that category.
    """

    return _t.list_indices_by_category(category)


@_make_tool
def compute_difference_between_indices(index_a: str, index_b: str, year: int) -> float:
    """Return (index_a – index_b) cumulative return for the given *year*.

    Args:
        index_a (str): First index (canonical name or alias).
        index_b (str): Second index (canonical name or alias).
        year (int): Fiscal year.

    Returns:
        float: Numeric difference (positive if index_a > index_b).
    """

    return _t.compute_difference_between_indices(index_a, index_b, year)

###############################################################################
# Distractor / supplementary tools – *not required* for the optimal plan
###############################################################################


@_make_tool
def list_economic_events_between(start_date: str, end_date: str) -> List[Dict]:
    """Return macro-economic events recorded between two ISO dates.

    Args:
        start_date (str): Start date in YYYY-MM-DD format.
        end_date (str): End date in YYYY-MM-DD format.

    Returns:
        List[Dict]: Dicts with keys ``event_date``, ``description``, ``impact_score``.
    """

    return _t.list_economic_events_between(start_date, end_date)


@_make_tool
def get_average_impact_score(year: int) -> float:
    """Average *impact_score* of macro-economic events during *year* (distractor).

    Args:
        year (int): Calendar year.

    Returns:
        float: Average impact score for that year (0.0 if no events).
    """

    return _t.get_average_impact_score(year)

###############################################################################
# Public registry of tool objects expected by agent_runner.py
###############################################################################

TOOLS = [
    list_all_canonical_indices,
    list_all_aliases,
    resolve_alias,
    list_years_for_index,
    get_cumulative_return,
    list_indices_by_category,
    compute_difference_between_indices,
    list_economic_events_between,
    get_average_impact_score,
]