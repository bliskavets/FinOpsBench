from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This proxy module exposes **exactly the same public helpers** that exist in
*tools_augmented.py* but wraps each of them with the `@_make_tool` decorator
from *smolagents*.  The resulting callables (objects of type
`smolagents.Tool`) are collected in the public ``TOOLS`` list which the
`agent_runner.py` script imports and wires into a `ToolCallingAgent`.

Nothing in here contains business logic – we merely forward the calls to the
real implementations located in *tools_augmented.py*.
"""

from typing import List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-level functions (real logic lives in *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_departments,
    get_department_name,
    find_department_codes_by_keyword,
    list_expense_categories,
    get_category_name,
    find_category_codes_by_keyword,
    get_expense_amount,
    calculate_percentage_change,
    format_percentage,
    get_total_expense_for_year,
    get_average_expense_by_category,
)

###############################################################################
# Thin wrappers – one per function to be exposed as an agent tool
###############################################################################


@_make_tool
def list_departments_tool() -> List[str]:
    """Return every department code available in the dataset.

    Args:
        None
    Returns:
        List[str]: e.g. ["HR", "MKT", "RD", ...]
    """
    return list_departments()


@_make_tool
def get_department_name_tool(dept_code: str) -> str:
    """Return the human-readable name of a department code.

    Args:
        dept_code (str): Department code such as "RD".
    Returns:
        str: Long name, e.g. "Research & Development".
    """
    return get_department_name(dept_code)


@_make_tool
def find_department_codes_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search department names for *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to look for.
    Returns:
        List[str]: Matching department codes sorted alphabetically.
    """
    return find_department_codes_by_keyword(keyword)


@_make_tool
def list_expense_categories_tool() -> List[str]:
    """Return every expense category code in the dataset.

    Args:
        None
    Returns:
        List[str]: e.g. ["CAPEX", "OPERATE", "RESEARCH", ...]
    """
    return list_expense_categories()


@_make_tool
def get_category_name_tool(cat_code: str) -> str:
    """Return the long name for an expense category code.

    Args:
        cat_code (str): Category code such as "RESEARCH".
    Returns:
        str: Human-readable name, e.g. "Research Expense".
    """
    return get_category_name(cat_code)


@_make_tool
def find_category_codes_by_keyword_tool(keyword: str) -> List[str]:
    """Fuzzy-search category names for *keyword* (case-insensitive).

    Args:
        keyword (str): Sub-string to look for.
    Returns:
        List[str]: Matching category codes sorted alphabetically.
    """
    return find_category_codes_by_keyword(keyword)


@_make_tool
def get_expense_amount_tool(year: int, dept_code: str, cat_code: str) -> float:
    """Return the expense (in millions) for the given (year, dept, category).

    Args:
        year (int): Fiscal year, e.g. 2015.
        dept_code (str): Department code, e.g. "RD".
        cat_code (str): Category code, e.g. "RESEARCH".
    Returns:
        float: Expense amount expressed in millions of USD.
    """
    return get_expense_amount(year, dept_code, cat_code)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* ➜ *new_value*.

    Args:
        old_value (float): Baseline value.
        new_value (float): New value to compare.
    Returns:
        float: Percentage change (negative means decrease).
    """
    return calculate_percentage_change(old_value, new_value)


@_make_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string with a given precision.

    Args:
        value (float): Value to format.
        decimals (int, optional): Number of decimal places. Defaults to 1.
    Returns:
        str: Formatted percentage string, e.g. "-1.0%".
    """
    return format_percentage(value, decimals)


# ---------------------------------------------------------------------------
# Distraction / auxiliary tools (not required for optimal solution)
# ---------------------------------------------------------------------------


@_make_tool
def get_total_expense_for_year_tool(year: int) -> float:
    """Return the total company expense for a given fiscal year.

    Args:
        year (int): Fiscal year.
    Returns:
        float: Total expense expressed in millions of USD.
    """
    return get_total_expense_for_year(year)


@_make_tool
def get_average_expense_by_category_tool(year: int, cat_code: str) -> float:
    """Average expense across departments for *cat_code* in *year*.

    Args:
        year (int): Fiscal year.
        cat_code (str): Expense category code.
    Returns:
        float: Average expense in millions of USD.
    """
    return get_average_expense_by_category(year, cat_code)


# ---------------------------------------------------------------------------
# Public registry consumed by *agent_runner.py*
# ---------------------------------------------------------------------------

TOOLS = [
    # Core tools
    list_departments_tool,
    get_department_name_tool,
    find_department_codes_by_keyword_tool,
    list_expense_categories_tool,
    get_category_name_tool,
    find_category_codes_by_keyword_tool,
    get_expense_amount_tool,
    calculate_percentage_change_tool,
    format_percentage_tool,
    # Distraction tools (kept at the end)
    get_total_expense_for_year_tool,
    get_average_expense_by_category_tool,
]
