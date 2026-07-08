from __future__ import annotations

"""tool_proxy.py – expose the helpers in *tools_augmented.py* as
smolagents-compatible tools.

Every wrapper here is decorated with ``@smolagents.tools.tool`` so that the
*smolagents* runtime can discover each callable’s signature and docstring and
build the JSON schema it needs for function-calling chat models.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_available_debt_classifications,
    list_issue_ids_by_classification,
    get_issue_description,
    list_due_years_for_issue,
    get_maturity_amount,
    list_maturities_between_years,
    get_total_maturities_for_classification,
    get_random_issue_id,
)

###############################################################################
# Core discovery helpers
###############################################################################


@_make_tool
def get_available_debt_classifications_tool() -> List[str]:
    """Return every distinct debt *classification* present in the database.

    Returns:
        List[str]: Sorted list of unique classification strings (e.g. ``["long_term", "short_term"]``).
    """

    return get_available_debt_classifications()


@_make_tool
def list_issue_ids_by_classification_tool(classification: str) -> List[int]:
    """Return all ``issue_id`` values that belong to *classification*.

    Args:
        classification (str): Desired classification label (for example, ``"long_term"``).

    Returns:
        List[int]: Ordered list of matching ``issue_id`` integers.
    """

    return list_issue_ids_by_classification(classification)


@_make_tool
def get_issue_description_tool(issue_id: int) -> str:
    """Return the human-readable description for one debt issue.

    Args:
        issue_id (int): Primary-key of the debt issue.

    Returns:
        str: Description text (e.g. "Consolidated Long-Term Debt").
    """

    return get_issue_description(issue_id)


###############################################################################
# Maturity-schedule helpers
###############################################################################


@_make_tool
def list_due_years_for_issue_tool(issue_id: int) -> List[int]:
    """List every calendar year for which *issue_id* has a scheduled maturity.

    Args:
        issue_id (int): Numeric ID of the debt issue.

    Returns:
        List[int]: Sorted list of calendar years (e.g. ``[2009, 2010, 2011]``).
    """

    return list_due_years_for_issue(issue_id)


@_make_tool
def get_maturity_amount_tool(issue_id: int, year: int) -> int:
    """Return the amount due for *issue_id* in *year*.

    Args:
        issue_id (int): Debt issue identifier.
        year (int): Calendar year of interest (e.g. ``2012``).

    Returns:
        int: Amount expressed in *thousands* of U.S. dollars.
    """

    return get_maturity_amount(issue_id, year)


@_make_tool
def list_maturities_between_years_tool(issue_id: int, start_year: int, end_year: int) -> List[Tuple[int, int]]:
    """Return maturity amounts for *issue_id* between two years (inclusive).

    Args:
        issue_id (int): Identifier of the debt issue.
        start_year (int): First calendar year in the range (inclusive).
        end_year (int): Last calendar year in the range (inclusive).

    Returns:
        List[Tuple[int, int]]: Sorted list of ``(year, amount_thousands)`` tuples.
    """

    return list_maturities_between_years(issue_id, start_year, end_year)


###############################################################################
# Aggregate / convenience helpers
###############################################################################


@_make_tool
def get_total_maturities_for_classification_tool(classification: str, start_year: int, end_year: int) -> int:
    """Aggregate maturities for ALL issues belonging to *classification*.

    Args:
        classification (str): Classification label (e.g. ``"long_term"``).
        start_year (int): First year of the inclusive window.
        end_year (int): Last year of the inclusive window.

    Returns:
        int: Total amount (thousands of USD) for the specified window.
    """

    return get_total_maturities_for_classification(classification, start_year, end_year)


@_make_tool
def get_random_issue_id_tool() -> int:
    """Return a random ``issue_id`` from the database (mostly a decoy).

    Returns:
        int: Randomly selected debt-issue ID.
    """

    return get_random_issue_id()


###############################################################################
# Public list consumed by `agent_runner.py`
###############################################################################

TOOLS = [
    get_available_debt_classifications_tool,
    list_issue_ids_by_classification_tool,
    get_issue_description_tool,
    list_due_years_for_issue_tool,
    get_maturity_amount_tool,
    list_maturities_between_years_tool,
    get_total_maturities_for_classification_tool,
    get_random_issue_id_tool,
]
