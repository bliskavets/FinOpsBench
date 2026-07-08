from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
Expose the helper functions defined in ``tools_augmented`` as *smolagents*
Tools so that they can be consumed by ``agent_runner.py`` (or any other
orchestration layer).  Each wrapper merely forwards its arguments to the
underlying implementation – **no business logic is added** – but every
wrapper contains a *complete* Google-style docstring so that *smolagents*
can auto-generate the JSON schemas it needs.
"""

from typing import List, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_all_items,
    search_items_by_keyword,
    list_years_for_item,
    list_segments_for_item_year,
    get_balance_sheet_amount,
    get_consolidated_working_capital,
    get_income_statement_amount,
    get_cash_flow_amount,
    calculate_raw_change,
    format_percentage_change,
)

###############################################################################
# Wrapper functions – each decorated with @_make_tool                         #
###############################################################################


@_make_tool
def list_all_items_tool() -> List[str]:
    """Return a lexicographically sorted list of *all* balance-sheet items.

    Returns:
        List[str]: Alphabetically ordered list such as
            ``["accounts payable", "working capital", ...]``.
    """

    return list_all_items()


@_make_tool
def search_items_by_keyword_tool(keyword: str) -> List[str]:
    """Perform a *case-insensitive* substring search over item names.

    Args:
        keyword (str): Substring to search for, e.g. ``"capital"``.

    Returns:
        List[str]: Every item name that contains *keyword*.
    """

    return search_items_by_keyword(keyword)


@_make_tool
def list_years_for_item_tool(item_name: str, segment: str = "consolidated") -> List[int]:
    """List fiscal years that report *item_name* in the specified *segment*.

    Args:
        item_name (str): Exact label of the balance-sheet line item.
        segment (str, optional): Corporate segment to query. Defaults to
            ``"consolidated"``.

    Returns:
        List[int]: Sorted list of years (e.g. ``[2010, 2011, 2012]``).
    """

    return list_years_for_item(item_name, segment)


@_make_tool
def list_segments_for_item_year_tool(item_name: str, year: int) -> List[str]:
    """Return all reporting segments that carry *item_name* in *year*.

    Args:
        item_name (str): Balance-sheet line item.
        year (int): Fiscal year, e.g. ``2012``.

    Returns:
        List[str]: Segment names such as ``["consolidated", "europe"]``.
    """

    return list_segments_for_item_year(item_name, year)


@_make_tool
def get_balance_sheet_amount_tool(
    year: int,
    item_name: str,
    segment: str = "consolidated",
) -> Optional[float]:
    """Retrieve the numeric amount (in millions) for a balance-sheet item.

    Args:
        year (int): Fiscal year (e.g. ``2011``).
        item_name (str): Exact name of the balance-sheet metric.
        segment (str, optional): Reporting segment to query. Defaults to
            ``"consolidated"``.

    Returns:
        Optional[float]: Amount in millions or ``None`` if the data point is
            missing.
    """

    return get_balance_sheet_amount(year, item_name, segment)


@_make_tool
def get_consolidated_working_capital_tool(year: int) -> Optional[float]:
    """Shortcut to fetch *working capital* for *year* from the consolidated segment.

    Args:
        year (int): Target fiscal year.

    Returns:
        Optional[float]: Working-capital balance in millions, or ``None`` if
            unavailable.
    """

    return get_consolidated_working_capital(year)


@_make_tool
def get_income_statement_amount_tool(year: int, item_name: str) -> Optional[float]:
    """Retrieve an income-statement figure (mostly noise for the main task).

    Args:
        year (int): Fiscal year.
        item_name (str): Income-statement line item.

    Returns:
        Optional[float]: Amount in millions, or ``None`` if absent.
    """

    return get_income_statement_amount(year, item_name)


@_make_tool
def get_cash_flow_amount_tool(year: int, item_name: str) -> Optional[float]:
    """Retrieve a cash-flow statement figure (also largely a distractor).

    Args:
        year (int): Fiscal year.
        item_name (str): Cash-flow line item.

    Returns:
        Optional[float]: Amount in millions, or ``None`` if absent.
    """

    return get_cash_flow_amount(year, item_name)


@_make_tool
def calculate_raw_change_tool(new_value: float, old_value: float) -> float:
    """Compute the arithmetic difference ``new_value − old_value``.

    Args:
        new_value (float): More recent figure.
        old_value (float): Baseline figure.

    Returns:
        float: Raw change (same units as inputs).
    """

    return calculate_raw_change(new_value, old_value)


@_make_tool
def format_percentage_change_tool(new_value: float, old_value: float) -> str:
    """Return the percent change from *old_value* to *new_value*.

    Args:
        new_value (float): More recent value.
        old_value (float): Baseline value.

    Returns:
        str: Percentage change formatted with one decimal place and a percent
            sign (e.g. ``"14.0%"``).
    """

    return format_percentage_change(new_value, old_value)


###############################################################################
# Public export: list of Tool objects --------------------------------------- #
###############################################################################

TOOLS = [
    list_all_items_tool,
    search_items_by_keyword_tool,
    list_years_for_item_tool,
    list_segments_for_item_year_tool,
    get_balance_sheet_amount_tool,
    get_consolidated_working_capital_tool,
    get_income_statement_amount_tool,  # noise
    get_cash_flow_amount_tool,         # noise
    calculate_raw_change_tool,
    format_percentage_change_tool,
]
