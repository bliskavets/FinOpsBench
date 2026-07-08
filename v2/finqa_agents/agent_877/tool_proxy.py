from __future__ import annotations
"""tool_proxy.py – Glue-layer between the helper functions in *tools_augmented.py*
and HuggingFace’s *smolagents* `ToolCallingAgent` used by `agent_runner.py`.

Every helper is wrapped with the @_make_tool decorator so that the agent can
invoke it via structured function-calling.  The list `TOOLS` is what
`agent_runner.py` imports and feeds to the agent.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helpers that will be exposed as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_categories,
    list_years_for_category,
    list_quarters_for_year,
    get_category_amount_for_quarter,
    get_debt_sec_loans_amount_for_quarter,
    sum_values,
    get_max_value,
    get_average_value,
    get_equity_securities_total_for_year,
)

###############################################################################
# 🛠  Tool wrappers                                                           #
###############################################################################


@_make_tool
def list_financial_categories_tool() -> List[str]:
    """Return an alphabetically-sorted list with the names of every financial
    line-item *category* stored in the synthetic database.

    Args:
    Returns:
        List of category names (e.g. ["cash and equivalents", "debt securities and loans"…]).
    """

    return list_financial_categories()


@_make_tool
def list_years_for_category_tool(category_name: str) -> List[int]:
    """Return the fiscal years for which *category_name* has data.

    Args:
        category_name: Exact line-item name – e.g. "debt securities and loans".
    Returns:
        Sorted list of years such as ``[2013, 2014, 2015]``.
    """

    return list_years_for_category(category_name)


@_make_tool
def list_quarters_for_year_tool(year: int) -> List[int]:
    """Return the quarter numbers (1-4) available for the specified fiscal *year*.

    Args:
        year: Fiscal year of interest (e.g. 2014).
    Returns:
        List of quarter indices – normally ``[1, 2, 3, 4]``.
    """

    return list_quarters_for_year(year)


@_make_tool
def get_category_amount_for_quarter_tool(
    category_name: str, year: int, quarter: int
) -> Optional[int]:
    """Fetch the amount (in millions) recorded for *category_name* in a given
    *year* / *quarter*.

    Args:
        category_name: Line-item name (e.g. "operating expenses").
        year: Fiscal year – e.g. ``2015``.
        quarter: Quarter number – 1 through 4.
    Returns:
        Amount in millions, or ``None`` if no record exists.
    """

    return get_category_amount_for_quarter(category_name, year, quarter)


@_make_tool
def get_debt_sec_loans_amount_for_quarter_tool(year: int, quarter: int) -> Optional[int]:
    """Convenience wrapper confined to the category **"debt securities and loans"**.

    Args:
        year: Fiscal year (e.g. 2014).
        quarter: Quarter number (1-4).
    Returns:
        Amount in millions for the specified quarter, or ``None`` if absent.
    """

    return get_debt_sec_loans_amount_for_quarter(year, quarter)


@_make_tool
def sum_values_tool(numbers: List[int]) -> int:
    """Return the arithmetic sum of all integers in *numbers*.

    Args:
        numbers: List of integers to add.
    Returns:
        The sum of the list (0 for an empty list).
    """

    return sum_values(numbers)


@_make_tool
def get_max_value_tool(numbers: List[int]) -> Optional[int]:
    """Return the maximum integer contained in *numbers*.

    Args:
        numbers: List of integers.
    Returns:
        The largest integer, or ``None`` if *numbers* is empty.
    """

    return get_max_value(numbers)


# ---------------------------------------------------------------------------
# Optional / auxiliary tools – not strictly needed for solving the task
# ---------------------------------------------------------------------------


@_make_tool
def get_average_value_tool(numbers: List[int]) -> Optional[float]:
    """Return the arithmetic mean of *numbers* (provided mainly as a decoy).

    Args:
        numbers: List of integers.
    Returns:
        Mean value, or ``None`` when the list is empty.
    """

    return get_average_value(numbers)


@_make_tool
def get_equity_securities_total_for_year_tool(year: int) -> Optional[int]:
    """Return the yearly total for the line-item "equity securities".

    Args:
        year: Fiscal year of interest.
    Returns:
        Aggregated amount in millions, or ``None`` if data are missing.
    """

    return get_equity_securities_total_for_year(year)


###############################################################################
# Export – list of tool callables imported by *agent_runner.py*              #
###############################################################################

TOOLS = [
    list_financial_categories_tool,
    list_years_for_category_tool,
    list_quarters_for_year_tool,
    get_category_amount_for_quarter_tool,
    get_debt_sec_loans_amount_for_quarter_tool,
    sum_values_tool,
    get_max_value_tool,
    get_average_value_tool,
    get_equity_securities_total_for_year_tool,
]