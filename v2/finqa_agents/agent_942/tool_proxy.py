from __future__ import annotations

"""tool_proxy.py
This file exposes thin, LLM-callable wrappers around the helper functions that
actually talk to the synthetic SQLite finance database.  Each wrapper is
registered as a *smolagents* tool via the ``@_make_tool`` decorator so that the
agent created in *agent_runner.py* can discover and invoke them.

Every public helper listed in ``tools_augmented.__all__`` is surfaced here so
that the available capability set is identical.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *real* implementation functions (prefixed with an underscore to
# indicate they are internal and should not be called by the LLM directly).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_financial_items as _list_financial_items,
    get_item_id as _get_item_id,
    list_years_for_item as _list_years_for_item,
    get_financial_amount as _get_financial_amount,
    calculate_percentage_change as _calculate_percentage_change,
    list_rd_departments as _list_rd_departments,
    get_rd_department_expense as _get_rd_department_expense,
    total_rd_expense_via_departments as _total_rd_expense_via_departments,
    get_exchange_rate as _get_exchange_rate,
)

# ---------------------------------------------------------------------------
# Finance-oriented tools (core + a few distractors)
# ---------------------------------------------------------------------------

@_make_tool
def list_financial_items_tool() -> List[str]:
    """Return every financial line-item tracked in the database (e.g. "Revenue").

    Returns:
        List[str]: Sorted list of line-item names.
    """

    return _list_financial_items()


@_make_tool
def get_item_id_tool(item_name: str) -> int:
    """Map a human-readable *item_name* to its internal numeric identifier.

    Args:
        item_name (str): Exact line-item name (case-sensitive).

    Returns:
        int: Corresponding database primary-key.
    """

    return _get_item_id(item_name)


@_make_tool
def list_years_for_item_tool(item_name: str) -> List[int]:
    """List fiscal years for which data exist for *item_name*.

    Args:
        item_name (str): Financial line-item (e.g. "R&D Expense").

    Returns:
        List[int]: Ascending list of fiscal years (YYYY).
    """

    return _list_years_for_item(item_name)


@_make_tool
def get_financial_amount_tool(item_name: str, year: int, currency: str = "USD") -> float:
    """Fetch the reported amount for *item_name* in *year*.

    Args:
        item_name (str): Financial line-item name.
        year (int): Fiscal year (e.g. 2015).
        currency (str, optional): Desired currency; currently only "USD" is supported.

    Returns:
        float: Amount expressed in **millions** of the requested currency.
    """

    return _get_financial_amount(item_name, year, currency=currency)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* → *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): Updated value.

    Returns:
        float: Percentage change; negative denotes a decrease.
    """

    return _calculate_percentage_change(old_value, new_value)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not required for the optimal solution
# but surfaced for completeness.
# ---------------------------------------------------------------------------

@_make_tool
def list_rd_departments_tool() -> List[str]:
    """Return names of all R&D sub-departments (purely informational)."""

    return _list_rd_departments()


@_make_tool
def get_rd_department_expense_tool(dept_name: str, year: int) -> float:
    """Return R&D expense for a specific *dept_name* in *year*.

    Args:
        dept_name (str): Department name (e.g. "Chemistry R&D").
        year (int): Fiscal year.

    Returns:
        float: Expense in millions USD.
    """

    return _get_rd_department_expense(dept_name, year)


@_make_tool
def total_rd_expense_via_departments_tool(year: int) -> float:
    """Sum department-level R&D expenses to derive the company-wide figure.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Total R&D expense in millions USD calculated via departmental roll-up.
    """

    return _total_rd_expense_via_departments(year)


@_make_tool
def get_exchange_rate_tool(date: str, from_currency: str, to_currency: str) -> float:
    """Return the FX rate for a given currency pair on *date*.

    Args:
        date (str): ISO date (YYYY-MM-DD).
        from_currency (str): Base currency (ISO code).
        to_currency (str): Quote currency (ISO code).

    Returns:
        float: Exchange rate (to_currency per from_currency).
    """

    return _get_exchange_rate(date, from_currency, to_currency)


# ---------------------------------------------------------------------------
# Public list of tool objects consumed by *agent_runner.py*
# ---------------------------------------------------------------------------
TOOLS = [
    list_financial_items_tool,
    get_item_id_tool,
    list_years_for_item_tool,
    get_financial_amount_tool,
    calculate_percentage_change_tool,
    list_rd_departments_tool,
    get_rd_department_expense_tool,
    total_rd_expense_via_departments_tool,
    get_exchange_rate_tool,
]
