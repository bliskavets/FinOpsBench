from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin compatibility layer that exposes the *raw* helper functions contained
in ``tools_augmented.py`` as *smolagents*-compatible Tool objects so that
``agent_runner.py`` can import a single ``TOOLS`` list and pass it straight
into ``ToolCallingAgent``.

No additional business logic is implemented here – we simply wrap each helper
via the ``@smolagents.tools.tool`` decorator and group the resulting objects
into the exported ``TOOLS`` list.
"""

from typing import List

from smolagents.tools import tool as _make_tool  # type: ignore – provided at run-time

from tools_augmented import (
    list_all_subsidiaries,
    get_ownership_percentage,
    get_revenues,
    get_shareholders_equity,
    get_operating_income,
    get_risk_rating,
)

###############################################################################
# Core tools (required for solving the user’s task)                           #
###############################################################################


@_make_tool
def list_all_subsidiaries_tool() -> List[str]:
    """Return an *unordered* list with the names of every subsidiary stored in
    the finance database.

    Returns:
        A list of subsidiary names (strings).
    """

    return list_all_subsidiaries()


@_make_tool
def get_ownership_percentage_tool(subsidiary_name: str) -> float:  # noqa: D401 – imperative style
    """Return the economic ownership percentage AES holds in a given subsidiary.

    Args:
        subsidiary_name: Exact, case-sensitive name of the subsidiary.

    Returns:
        Percentage interest (e.g., 49.6 means 49.6 %).
    """

    return get_ownership_percentage(subsidiary_name)


@_make_tool
def get_revenues_tool(subsidiary_name: str, year: int) -> float:
    """Fetch revenues (USD millions) for *subsidiary_name* in *year*.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Revenues expressed in millions of U.S. dollars.
    """

    return get_revenues(subsidiary_name, year)


@_make_tool
def get_shareholders_equity_tool(subsidiary_name: str, year: int) -> float:
    """Fetch shareholders’ equity (USD millions) for *subsidiary_name* in *year*.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Shareholders’ equity expressed in millions of U.S. dollars.
    """

    return get_shareholders_equity(subsidiary_name, year)

###############################################################################
# Supplementary / distraction tools – NOT required for the optimal solution  #
###############################################################################


@_make_tool
def get_operating_income_tool(subsidiary_name: str, year: int) -> float:
    """Return operating income (noise field) for a subsidiary.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Operating income in millions of U.S. dollars.
    """

    return get_operating_income(subsidiary_name, year)


@_make_tool
def get_risk_rating_tool(subsidiary_name: str, year: int) -> str:
    """Return a credit-style risk rating for a subsidiary in the specified year.

    Args:
        subsidiary_name: Name of the subsidiary.
        year: Four-digit fiscal year (e.g., 2000).

    Returns:
        Rating such as "AAA", "BBB", etc.  Mainly provided as a distraction.
    """

    return get_risk_rating(subsidiary_name, year)

###############################################################################
# Public export consumed by ``agent_runner.py``                               #
###############################################################################

TOOLS = [
    list_all_subsidiaries_tool,
    get_ownership_percentage_tool,
    get_revenues_tool,
    get_shareholders_equity_tool,
    get_operating_income_tool,  # noise
    get_risk_rating_tool,       # noise
]
