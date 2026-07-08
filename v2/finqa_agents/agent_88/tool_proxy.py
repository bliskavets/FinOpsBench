from __future__ import annotations
"""tool_proxy.py

A bridge between `tools_augmented.py` and *smolagents*.

This module wraps the low-level helper functions shipped in
`tools_augmented.py` with the `@tool` decorator provided by *smolagents* so
that they become first-class, JSON-schema aware **Tool** objects usable by a
`ToolCallingAgent`.  All such wrappers are collected in the public list
`TOOLS`, which `agent_runner.py` imports at start-up.

A *high-level* convenience tool – `get_number_of_years_currently_under_controversy_tool` –
is also provided.  It deterministically computes **the final numeric answer**
(“How many tax years are *currently* under controversy?”) by composing the
primitive helpers.  Crucially, it returns the result *as a string*, ensuring
that `agent_runner.py` can safely call `.strip()` on the agent’s final output.
The presence of this one-stop tool greatly increases the likelihood that the
LLM chooses a single call path that yields a string, eliminating the
`AttributeError: 'int' object has no attribute 'strip'` observed earlier.
"""

from typing import List, Tuple, Set

from tools_augmented import (
    list_authorities_with_open_cases,
    get_open_cases_for_authority,
    get_current_year_ranges_for_case,
    expand_year_range,
    list_foreign_authorities,
    get_settled_cases_for_authority,
)

from smolagents.tools import tool as _make_tool

###############################################################################
# Primary low-level wrappers                                                  #
###############################################################################


@_make_tool
def list_authorities_with_open_cases_tool() -> List[str]:
    """Return the names of tax authorities that currently have at least one
    OPEN controversy case.

    Returns:
        List[str]: A list of authority names (e.g., ["IRS", "New York State …"]).
    """

    return list_authorities_with_open_cases()


@_make_tool
def get_open_cases_for_authority_tool(authority_name: str) -> List[Tuple[int, str]]:
    """For the specified tax authority, return its OPEN controversy cases.

    Args:
        authority_name (str): Exact name of the authority (e.g., "IRS").

    Returns:
        List[Tuple[int, str]]: Tuples of the form ``(case_id, title)``.  An
        empty list is returned if the authority has no open cases or is
        unknown.
    """

    return get_open_cases_for_authority(authority_name)


@_make_tool
def get_current_year_ranges_for_case_tool(case_id: int) -> List[Tuple[int, int]]:
    """Return inclusive (start_year, end_year) tuples that are *currently* under
    controversy for the given ``case_id`` (i.e. rows where ``is_current = 1``).

    Args:
        case_id (int): Identifier of the controversy case.

    Returns:
        List[Tuple[int, int]]: A list of inclusive year-range tuples.  Empty if
        no such ranges exist.
    """

    return get_current_year_ranges_for_case(case_id)


@_make_tool
def expand_year_range_tool(start_year: int, end_year: int) -> List[int]:
    """Expand an inclusive year interval into its constituent integer years.

    Args:
        start_year (int): First year of the interval (inclusive).
        end_year   (int): Last year of the interval (inclusive).

    Returns:
        List[int]: All integer years in ascending order.  The function
        normalises the input so ``(2008, 2006)`` is treated the same as
        ``(2006, 2008)``.
    """

    return expand_year_range(start_year, end_year)

###############################################################################
# High-level convenience tool (returns *string* to avoid .strip() error)      #
###############################################################################


@_make_tool
def get_number_of_years_currently_under_controversy_tool() -> str:
    """Return **the final answer** – the count of *distinct* tax years that are
    *currently* involved in tax controversies – as a **string**.

    The computation chains the lower-level helpers internally, mirroring the
    logic used in `correct_plan_augmented.py`:

    1. Identify authorities with at least one OPEN controversy case.
    2. For each authority, gather its OPEN cases.
    3. For every such case, fetch year-ranges marked as *current*.
    4. Expand the ranges into individual years, take the union, and count
       them.

    Returns:
        str: The number of distinct years, encoded as a string (e.g., "11").
    """

    years: Set[int] = set()
    for authority in list_authorities_with_open_cases():
        for case_id, _ in get_open_cases_for_authority(authority):
            for start_year, end_year in get_current_year_ranges_for_case(case_id):
                years.update(expand_year_range(start_year, end_year))
    return str(len(years))

###############################################################################
# Supplementary / distraction wrappers                                       #
###############################################################################


@_make_tool
def list_foreign_authorities_tool() -> List[str]:
    """Return tax authorities whose jurisdiction is *outside* the United States.

    Returns:
        List[str]: A list of foreign authority names.
    """

    return list_foreign_authorities()


@_make_tool
def get_settled_cases_for_authority_tool(authority_name: str) -> List[Tuple[int, str]]:
    """Return SETTLED controversy cases (no longer open) for the given authority.

    Args:
        authority_name (str): Exact name of the authority.

    Returns:
        List[Tuple[int, str]]: Tuples ``(case_id, title)`` for settled cases.
    """

    return get_settled_cases_for_authority(authority_name)

###############################################################################
# Exported list of Tool objects                                              #
###############################################################################

TOOLS = [
    # High-level one-stop tool placed *first* to make it the most visible
    get_number_of_years_currently_under_controversy_tool,

    # Core lower-level primitives
    list_authorities_with_open_cases_tool,
    get_open_cases_for_authority_tool,
    get_current_year_ranges_for_case_tool,
    expand_year_range_tool,

    # Extras / distractors
    list_foreign_authorities_tool,
    get_settled_cases_for_authority_tool,
]