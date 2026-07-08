from __future__ import annotations

"""tool_proxy.py
Proxy layer that exposes the domain-specific functions defined in
`tools_augmented.py` to a *smolagents* ToolCallingAgent.

Each wrapper is decorated with `@_make_tool`, turning the plain Python
function into an object that an agent can invoke via the OpenAI
function-calling interface.  The wrappers contain minimal logic – they simply
forward the call to the underlying implementation – but they provide the
Google-style docstrings required by *smolagents*.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_expense_categories,
    search_expense_categories,
    get_expense_id,
    get_yoy_change,
    get_amortization_years,
    list_random_metric_names,
    get_random_metric,
)

###############################################################################
# Core tools that the agent actually needs for the optimal solution          #
###############################################################################

@_make_tool
def list_all_expense_categories_tool() -> List[str]:
    """Return every expense-category name stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of category names.
    """

    return list_all_expense_categories()


@_make_tool
def search_expense_categories_tool(keyword: str) -> List[str]:
    """Search for expense categories containing *keyword* (case-insensitive).

    Args:
        keyword (str): Substring to look for, e.g. "data".

    Returns:
        List[str]: Matching category names (empty list if no hits).
    """

    return search_expense_categories(keyword)


@_make_tool
def get_expense_id_tool(category: str) -> Optional[int]:
    """Map a human-readable *category* name to its internal primary-key ID.

    Args:
        category (str): Exact category name as stored in the DB.

    Returns:
        Optional[int]: Numeric *expense_id* or ``None`` if not found.
    """

    return get_expense_id(category)


@_make_tool
def get_yoy_change_tool(expense_id: int, fiscal_year: int) -> Optional[float]:
    """Return the year-over-year change for the given expense and fiscal year.

    Args:
        expense_id (int): Value obtained via ``get_expense_id_tool``.
        fiscal_year (int): The **later** year in the YoY pair (e.g. 2016).

    Returns:
        Optional[float]: Signed change in USD millions, or ``None`` if absent.
    """

    return get_yoy_change(expense_id, fiscal_year)


@_make_tool
def get_amortization_years_tool(expense_id: int) -> int:
    """Return the number of years over which the specified expense is amortised.

    Args:
        expense_id (int): Primary-key ID for the expense category.

    Returns:
        int: Amortisation period; defaults to 1 when no schedule exists.
    """

    return get_amortization_years(expense_id)

###############################################################################
# Supplementary / distraction tools – not needed for the optimal answer      #
###############################################################################

@_make_tool
def list_random_metric_names_tool() -> List[str]:
    """Return the names of miscellaneous (irrelevant) business metrics.

    Returns:
        List[str]: Metric names present in the database.
    """

    return list_random_metric_names()


@_make_tool
def get_random_metric_tool(name: str, year: int) -> Optional[float]:
    """Fetch an arbitrary business metric value (noise function).

    Args:
        name (str): Metric name from ``list_random_metric_names_tool``.
        year (int): Fiscal year.

    Returns:
        Optional[float]: Metric value or ``None`` when unavailable.
    """

    return get_random_metric(name, year)

###############################################################################
# Public list imported by `agent_runner.py`                                   #
###############################################################################

TOOLS = [
    list_all_expense_categories_tool,
    search_expense_categories_tool,
    get_expense_id_tool,
    get_yoy_change_tool,
    get_amortization_years_tool,
    # noise / distraction
    list_random_metric_names_tool,
    get_random_metric_tool,
]
