from __future__ import annotations

"""Proxy module that exposes every low-level database helper as a smolagents
Tool object.

agent_runner.py imports the constant `TOOLS` from here and feeds it directly
into a `ToolCallingAgent`.  Consequently, we must:
  1.  Re-export *exactly* the same callable functionality as lives in
      tools_augmented.py, but wrapped with the `@tool` decorator so that the
      agent can call them by name.
  2.  Assemble the decorated callables into the `TOOLS` list (order does not
      matter for smolagents, yet we keep a logical order).

Each wrapper’s name receives a “_tool” suffix to avoid clashing with the
original imported function names.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    find_issuer_id_by_name,
    list_security_ids_for_issuer,
    get_security_issue_year,
    get_security_type,
    get_security_value_thousand,
    list_securities_by_type,
    calculate_average_security_value_for_year,
    is_security_usd_denomination,
)

###############################################################################
# Core tools – required for solving the Kilimanjaro 2014 notes problem
###############################################################################


@_make_tool
def find_issuer_id_by_name_tool(partial_name: str) -> int:  # noqa: D401
    """Return the internal *issuer id* whose name matches the provided text.

    Args:
        partial_name: Sub-string (case-insensitive) that must appear in the
            issuer's name (e.g. "kilimanjaro").

    Returns:
        The integer id of the first issuer (alphabetical order) whose
        ``name`` column contains *partial_name*.
    """

    return find_issuer_id_by_name(partial_name)


@_make_tool
def list_security_ids_for_issuer_tool(issuer_id: int) -> List[int]:
    """List *all* security ids that belong to a specific issuer.

    Args:
        issuer_id: Primary-key value from the ``issuers`` table.

    Returns:
        A list of ids from the ``securities`` table that reference the
        supplied *issuer_id*.
    """

    return list_security_ids_for_issuer(issuer_id)


@_make_tool
def get_security_issue_year_tool(security_id: int) -> int:
    """Return the calendar year in which a security was issued.

    Args:
        security_id: Primary-key of the security in question.

    Returns:
        The issue year as an integer, e.g. **2014**.
    """

    return get_security_issue_year(security_id)


@_make_tool
def get_security_type_tool(security_id: int) -> str:
    """Return the *type* string for the given security.

    Args:
        security_id: Id of the security.

    Returns:
        A lowercase string such as "note", "bond", "swap", etc.
    """

    return get_security_type(security_id)


@_make_tool
def get_security_value_thousand_tool(security_id: int) -> int:
    """Return the face-value of a security in **thousands** of USD.

    Args:
        security_id: Id of the security whose value is requested.

    Returns:
        The numeric face-value (int) expressed in *thousands* of USD.
    """

    return get_security_value_thousand(security_id)

###############################################################################
# Additional / distraction tools – they exist in the DB but are not needed
# for the optimal reasoning path.  We expose them anyway for completeness.
###############################################################################


@_make_tool
def list_securities_by_type_tool(security_type: str) -> List[int]:
    """Return ids of all securities having a specified *security_type*.

    Args:
        security_type: Desired type string, e.g. "bond".

    Returns:
        List of integer ids across *all* issuers.
    """

    return list_securities_by_type(security_type)


@_make_tool
def calculate_average_security_value_for_year_tool(year: int) -> float:
    """Return the average face-value (in thousands) for *all* securities in a year.

    Args:
        year: Calendar year such as 2017.

    Returns:
        The arithmetic mean face-value expressed in thousands of USD.
    """

    return calculate_average_security_value_for_year(year)


@_make_tool
def is_security_usd_denomination_tool(security_id: int) -> bool:
    """Check whether a security is USD-denominated.

    Args:
        security_id: Primary-key of the security.

    Returns:
        True if the ``currency`` column equals "USD" (always true in this DB).
    """

    return is_security_usd_denomination(security_id)

###############################################################################
# Public export – the list consumed by agent_runner.py
###############################################################################

TOOLS = [
    find_issuer_id_by_name_tool,  # type: ignore[list-item]
    list_security_ids_for_issuer_tool,
    get_security_issue_year_tool,
    get_security_type_tool,
    get_security_value_thousand_tool,
    # Distraction helpers
    list_securities_by_type_tool,
    calculate_average_security_value_for_year_tool,
    is_security_usd_denomination_tool,
]
