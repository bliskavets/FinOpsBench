from __future__ import annotations

"""tool_proxy.py
---------------------------------------------------------------------
This module exposes a list named **TOOLS** that contains all callable
helpers an LLM agent may invoke via the *smolagents* framework.
Each helper is a thin wrapper around a function defined in
`tools_augmented.py` and is decorated with `@_make_tool`, turning it
into a *smolagents*-compatible Tool object.
---------------------------------------------------------------------
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_obligation_groups,
    get_obligation_types_for_group,
    list_all_obligation_types,
    get_obligation_amount_millions,
    get_total_commitments_for_year,
    get_years_available_for_obligation,
    sample_random_obligations,
)

###############################################################################
# Tool wrappers (must include full docstrings for *smolagents*)
###############################################################################


@_make_tool
def list_obligation_groups_tool() -> List[str]:
    """Return every high-level obligation group present in the database.

    Returns:
        A list of obligation-group names, e.g. ``["financial", "operating", "strategic"]``.
    """

    return list_obligation_groups()


@_make_tool
def get_obligation_types_for_group_tool(group_name: str) -> List[str]:
    """List the obligation types that belong to a specified group.

    Args:
        group_name: Name of the high-level group, for example ``"operating"``.

    Returns:
        A list of obligation-type names mapped to the supplied group.
    """

    return get_obligation_types_for_group(group_name)


@_make_tool
def list_all_obligation_types_tool() -> List[str]:
    """Return every obligation type available in the database.

    Returns:
        Alphabetically sorted list of obligation-type names.
    """

    return list_all_obligation_types()


@_make_tool
def get_obligation_amount_millions_tool(obligation_type: str, year: int) -> int:
    """Retrieve the disclosed amount (in millions USD) for one obligation.

    Args:
        obligation_type: Specific obligation category, e.g. ``"lease obligations"``.
        year: Calendar year to query, e.g. ``2015``.

    Returns:
        Commitment amount expressed in *millions* of U.S. dollars.
    """

    return get_obligation_amount_millions(obligation_type, year)


@_make_tool
def get_total_commitments_for_year_tool(year: int) -> int:
    """Return the aggregate "total" commitments figure for a given year.

    Args:
        year: Calendar year, for example ``2015``.

    Returns:
        Total commitments amount for the year, in millions of U.S. dollars.
    """

    return get_total_commitments_for_year(year)


@_make_tool
def get_years_available_for_obligation_tool(obligation_type: str) -> List[int]:
    """List all calendar years that have data for a particular obligation type.

    Args:
        obligation_type: Obligation category of interest.

    Returns:
        List of years (ints) for which the obligation has recorded amounts.
    """

    return get_years_available_for_obligation(obligation_type)


@_make_tool
def sample_random_obligations_tool(n: int = 5) -> List[Tuple[str, int, int]]:
    """Return *n* random obligation records – mostly a distraction helper.

    Args:
        n: Number of random rows to sample; defaults to 5.

    Returns:
        A list of tuples ``(obligation_type, year, amount_millions)``.
    """

    return sample_random_obligations(n)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_obligation_groups_tool,
    get_obligation_types_for_group_tool,
    list_all_obligation_types_tool,
    get_obligation_amount_millions_tool,
    get_total_commitments_for_year_tool,
    get_years_available_for_obligation_tool,
    sample_random_obligations_tool,
]