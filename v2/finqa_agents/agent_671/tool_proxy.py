from __future__ import annotations
"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions in *tools_augmented.py* as **smolagents-compatible**
callable tools.  Each wrapper provides a *complete* Google-style docstring so
`smolagents` can auto-generate a JSON schema for tool calling without raising
`DocstringParsingException`.

The list `TOOLS` is imported by *agent_runner.py* when it builds the
`ToolCallingAgent`.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_stock_plan_names,
    get_plan_id_by_name,
    list_years_with_grants,
    get_shares_granted,
    get_company_financials,
    get_shares_sold,
)

###############################################################################
# Primary tools – required to reach the correct answer                        #
###############################################################################

@_make_tool
def list_stock_plan_names_tool() -> List[str]:
    """Return every stock-compensation plan name.

    The names are sorted alphabetically so their ordering is deterministic.

    Args:
        None
    Returns:
        List[str]: Alphabetically sorted list of plan names.
    """
    return list_stock_plan_names()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> Optional[int]:
    """Translate a *plan name* to its internal numeric ``plan_id``.

    Args:
        plan_name (str): The **exact** text returned by
            `list_stock_plan_names_tool`.

    Returns:
        Optional[int]: Numeric identifier for the plan, or ``None`` if the
        name does not exist in the dataset.
    """
    return get_plan_id_by_name(plan_name)


@_make_tool
def list_years_with_grants_tool(
    plan_id: int,
    start_year: int,
    end_year: int,
) -> List[int]:
    """List fiscal years that contain share-grant data for *plan_id*.

    Args:
        plan_id (int): Numeric identifier of the stock plan obtained from
            `get_plan_id_by_name_tool`.
        start_year (int): First fiscal year in the inclusive search window.
        end_year (int): Last fiscal year (inclusive) in the search window.

    Returns:
        List[int]: Ascending list of fiscal years whose ``shares_granted``
        column is **non-NULL** for the specified plan.
    """
    return list_years_with_grants(plan_id, start_year, end_year)


@_make_tool
def get_shares_granted_tool(plan_id: int, year: int) -> Optional[int]:
    """Retrieve the number of shares granted for (*plan_id*, *year*).

    Args:
        plan_id (int): Numeric stock-plan identifier.
        year (int): Fiscal year of interest.

    Returns:
        Optional[int]: Number of shares granted, or ``None`` if the entry is
        missing or the value is ``NULL``.
    """
    return get_shares_granted(plan_id, year)

###############################################################################
# Supplementary / distraction tools – not required for the optimal solution   #
###############################################################################

@_make_tool
def get_company_financials_tool(year: int) -> Optional[Dict[str, float]]:
    """Return company *revenue* and *net income* for a given fiscal year.

    Args:
        year (int): Fiscal year to query.

    Returns:
        Optional[Dict[str, float]]: ``{"revenue": float, "net_income": float}``
        if the year exists, otherwise ``None``.
    """
    return get_company_financials(year)


@_make_tool
def get_shares_sold_tool(plan_id: int, year: int) -> Optional[int]:
    """Return the number of shares sold to employees for (*plan_id*, *year*).

    Args:
        plan_id (int): Numeric stock-plan identifier.
        year (int): Fiscal year of interest.

    Returns:
        Optional[int]: Shares sold, or ``None`` if there is no data.
    """
    return get_shares_sold(plan_id, year)

###############################################################################
# Aggregated list consumed by *agent_runner.py*                               #
###############################################################################

TOOLS = [
    list_stock_plan_names_tool,
    get_plan_id_by_name_tool,
    list_years_with_grants_tool,
    get_shares_granted_tool,
    # Distractor tools -----------------------------------------------------
    get_company_financials_tool,
    get_shares_sold_tool,
]
