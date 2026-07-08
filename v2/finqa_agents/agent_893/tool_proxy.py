from __future__ import annotations

"""tool_proxy.py

This file exposes the full set of callable tools (wrapped with the
@smolagents.tools.tool decorator) that the evaluation harness
(agent_runner.py) expects.  Each wrapper function merely forwards the
call to its implementation in *tools_augmented.py* but provides a
concise doc-string so that *smolagents* can auto-generate the JSON
schema required for tool calling.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_share_classes,
    get_share_class_id_by_name,
    get_year_end_balance,
    calculate_percentage,
    get_equity_events_for_class,
    count_equity_events,
)

###############################################################################
# Primary, task-relevant tools
###############################################################################

@_make_tool
def list_share_classes_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return meta-data for every share class stored in the database.

    Returns:
        A list where each entry is a dictionary with keys ``id``, ``name``,
        ``has_voting_rights`` and ``has_economic_rights``.
    """

    return list_share_classes()


@_make_tool
def get_share_class_id_by_name_tool(name: str) -> int:  # noqa: D401
    """Resolve the numeric identifier of a share class by its *name*.

    Args:
        name: Human-readable share-class name, e.g. "Class A" or "Class B".

    Returns:
        Internal integer id of the requested share class.
    """

    return get_share_class_id_by_name(name)


@_make_tool
def get_year_end_balance_tool(share_class_id: int, year: int) -> int:  # noqa: D401
    """Return the number of shares outstanding at year-end for a share class.

    Args:
        share_class_id: Internal numeric id obtained via
            ``get_share_class_id_by_name_tool``.
        year: Calendar year (e.g. 2017).

    Returns:
        Integer share balance at 31-Dec of the given year.
    """

    return get_year_end_balance(share_class_id, year)


@_make_tool
def calculate_percentage_tool(numerator: int, denominator: int, decimals: int = 1) -> str:  # noqa: E501
    """Return *numerator / denominator* formatted as a percentage string.

    Args:
        numerator: The top part of the fraction.
        denominator: The bottom part of the fraction.
        decimals: Number of decimal places (defaults to **1**).

    Returns:
        Percentage string with trailing "%" sign, e.g. "59.7%".
    """

    return calculate_percentage(numerator, denominator, decimals)

###############################################################################
# Supplementary / distraction tools – not required for the optimal plan
###############################################################################

@_make_tool
def get_equity_events_for_class_tool(
    share_class_id: int,
    start_date: str,
    end_date: str,
    limit: int = 20,
) -> List[Dict[str, Any]]:  # noqa: D401
    """Retrieve equity-event log rows for the given share class.

    Args:
        share_class_id: Numeric id of the share class.
        start_date: Inclusive start date (YYYY-MM-DD).
        end_date: Inclusive end date (YYYY-MM-DD).
        limit: Maximum number of rows to return (default **20**).

    Returns:
        List of dictionaries describing equity events.
    """

    return get_equity_events_for_class(share_class_id, start_date, end_date, limit)


@_make_tool
def count_equity_events_tool(start_date: str, end_date: str) -> int:  # noqa: D401
    """Count how many equity events occurred between two dates.

    Args:
        start_date: Inclusive start date (YYYY-MM-DD).
        end_date: Inclusive end date (YYYY-MM-DD).

    Returns:
        Integer count of matching equity events.
    """

    return count_equity_events(start_date, end_date)

###############################################################################
# Ordered list of tool objects expected by *agent_runner.py*
###############################################################################

TOOLS = [
    list_share_classes_tool,
    get_share_class_id_by_name_tool,
    get_year_end_balance_tool,
    calculate_percentage_tool,
    get_equity_events_for_class_tool,
    count_equity_events_tool,
]
