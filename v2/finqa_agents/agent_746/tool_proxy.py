"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~~
This file provides the list of callable *smolagents* tools that `agent_runner.py`
will import.  Each wrapper is created with `@_make_tool`, which lets the
*smolagents* library automatically expose the underlying Python functions as
JSON-schema compatible tools for the LLM agent.

The wrappers simply delegate to the real helper functions implemented in
`tools_augmented.py`.  Their doc-strings are intentionally explicit so that
*smolagents* can build an accurate schema for every tool.
"""

from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the domain-specific helpers that actually talk to the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_current_group_share_count,
    list_executive_names,
    get_spouse_names_for_executive,
    get_unvested_rsus_for_person,
    # distraction helpers – included to mirror the full tool surface
    list_all_people_with_unvested_rsus,
    get_total_rsus_for_person,
)

###############################################################################
# Primary tools – the ones truly needed to solve the task                    #
###############################################################################


@_make_tool
def get_current_group_share_count_tool() -> int:  # noqa: D401 – imperative
    """Return the share count currently reported for the entire group of
    executive officers and directors *as shown in the ownership table*.

    The figure already incorporates vested stock-option grants but **excludes**
    any unvested RSUs that vest more than 60 days after the record date.

    Returns:
        int: Base share count for the group (RSUs not included).
    """

    return get_current_group_share_count()


@_make_tool
def list_executive_names_tool() -> List[str]:
    """Return the full names of everyone marked as an executive/director in
    the database.

    Returns:
        List[str]: Alphabetically sorted list of executive names.
    """

    return list_executive_names()


@_make_tool
def get_spouse_names_for_executive_tool(executive_name: str) -> List[str]:
    """Return any spouse record(s) whose holdings are aggregated with the given
    executive in SEC filings.

    Args:
        executive_name (str): Exact name of the executive (e.g. "Tony Fadell").

    Returns:
        List[str]: Zero or more spouse names.
    """

    return get_spouse_names_for_executive(executive_name)


@_make_tool
def get_unvested_rsus_for_person_tool(person_name: str) -> int:
    """Return the quantity of *unvested* RSUs for the specified individual.

    The number reflects RSUs that were **excluded** from the published
    ownership table because they vest more than 60 days after the record date.

    Args:
        person_name (str): Exact name as stored in the database.

    Returns:
        int: Count of unvested RSUs (can be zero).
    """

    return get_unvested_rsus_for_person(person_name)

###############################################################################
# Supplementary / distraction tools – kept to mirror the full surface area   #
###############################################################################


@_make_tool
def list_all_people_with_unvested_rsus_tool() -> List[str]:
    """Return *every* individual (exec, spouse, random employee) who currently
    has any unvested RSUs.  Useful for exploratory analysis but **not**
    required for the optimal solution path.

    Returns:
        List[str]: Names of people with unvested RSUs.
    """

    return list_all_people_with_unvested_rsus()


@_make_tool
def get_total_rsus_for_person_tool(person_name: str) -> int:
    """Return the grand total of RSUs ever granted to `person_name` (vested +
    unvested).  This is provided mainly as a decoy.

    Args:
        person_name (str): Name of the individual.

    Returns:
        int: Total RSUs historically granted.
    """

    return get_total_rsus_for_person(person_name)

# ---------------------------------------------------------------------------
# The list that `agent_runner.py` expects to import                           
# ---------------------------------------------------------------------------

TOOLS = [
    get_current_group_share_count_tool,
    list_executive_names_tool,
    get_spouse_names_for_executive_tool,
    get_unvested_rsus_for_person_tool,
    # distraction tools
    list_all_people_with_unvested_rsus_tool,
    get_total_rsus_for_person_tool,
]
