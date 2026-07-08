from __future__ import annotations

"""tool_proxy.py

Expose the *augmented* finance-DB helper functions as **smolagents** tools so
that `agent_runner.py` can import them via the `TOOLS` variable.

Only four domain-specific capabilities are required (and therefore wrapped):

1. list_available_categories
2. list_subsidiaries_for_category
3. get_amounts_2013_2015
4. get_amounts_2016_2017

Each raw helper from `tools_augmented.py` is wrapped with the
`@smolagents.tools.tool` decorator so that *smolagents* can call them during
reasoning.
"""

from typing import List, Tuple

from tools_augmented import (
    list_available_categories,
    list_subsidiaries_for_category,
    get_amounts_2013_2015,
    get_amounts_2016_2017,
)
from smolagents.tools import tool as _make_tool

###############################################################################
# Wrapper functions – converted into smolagents-compatible Tools             #
###############################################################################


@_make_tool
def list_available_categories_tool() -> List[str]:
    """Return all obligation category names stored in the finance DB.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_available_categories()


@_make_tool
def list_subsidiaries_for_category_tool(category_name: str) -> List[str]:
    """Return subsidiaries reporting obligations for *category_name*.

    Args:
        category_name: Exact obligation category (case-sensitive).

    Returns:
        Alphabetically-sorted list of subsidiary names.
    """

    return list_subsidiaries_for_category(category_name)


@_make_tool
def get_amounts_2013_2015_tool(
    category_name: str,
    subsidiary_name: str,
) -> List[Tuple[int, float]]:
    """Fetch (year, amount) pairs for 2013–2015.

    Args:
        category_name: Obligation category to query.
        subsidiary_name: Subsidiary whose amounts are requested.

    Returns:
        List of `(year, amount)` tuples sorted by year.
    """

    return get_amounts_2013_2015(category_name, subsidiary_name)


@_make_tool
def get_amounts_2016_2017_tool(
    category_name: str,
    subsidiary_name: str,
) -> List[Tuple[int, float]]:
    """Fetch (year, amount) pairs for 2016–2017.

    Args:
        category_name: Obligation category to query.
        subsidiary_name: Subsidiary whose amounts are requested.

    Returns:
        List of `(year, amount)` tuples sorted by year.
    """

    return get_amounts_2016_2017(category_name, subsidiary_name)

###############################################################################
# Public list consumed by agent_runner.py                                    #
###############################################################################

TOOLS = [
    list_available_categories_tool,
    list_subsidiaries_for_category_tool,
    get_amounts_2013_2015_tool,
    get_amounts_2016_2017_tool,
]
