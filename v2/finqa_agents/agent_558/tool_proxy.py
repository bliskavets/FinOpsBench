from __future__ import annotations

"""tool_proxy.py

This file exposes the exact same tool functions that exist in tools_augmented.py
but wraps each one with the `@tool` decorator provided by *smolagents* so that
`agent_runner.py` can load and pass them to a `ToolCallingAgent`.

Only high-level, domain-specific tools are surfaced – the underlying SQL details
remain hidden from the language-model agent.
"""

from typing import Any, Dict, List

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the *raw* helper functions implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_id,
    list_statement_years,
    get_line_item_value,
    sum_quarterly_amount,
    calculate_percentage_change,
)

###############################################################################
# Wrap each helper with @tool so smolagents can generate JSON-schemas & call it
###############################################################################


@_make_tool
def list_companies_tool() -> List[Dict[str, Any]]:  # noqa: D401
    """Return a list of all companies stored in the synthetic finance database.

    Returns:
        List[Dict[str, Any]]: Each element has keys ``company_id``, ``ticker``
        and ``company_name``.
    """

    return list_companies()


@_make_tool
def find_company_id_tool(company_identifier: str) -> int:  # noqa: D401
    """Resolve a company to its internal numeric **company_id**.

    Args:
        company_identifier (str): Either the stock ticker (e.g. ``"CE"``) or
            the full company name (e.g. ``"Celanese"``).  Case-insensitive.

    Returns:
        int: Primary-key that uniquely identifies the company within the DB.
    """

    return find_company_id(company_identifier)


@_make_tool
def list_statement_years_tool(company_id: int) -> List[int]:  # noqa: D401
    """List fiscal years for which the company has an annual statement.

    Args:
        company_id (int): ID obtained from :pyfunc:`find_company_id_tool`.

    Returns:
        List[int]: Sorted list of years, e.g. ``[2015, 2016, 2017]``.
    """

    return list_statement_years(company_id)


@_make_tool
def get_line_item_value_tool(
    company_id: int,
    fiscal_year: int,
    line_label: str,
) -> float:  # noqa: D401
    """Fetch the value (in millions) for a specific line item in a fiscal year.

    Args:
        company_id (int): Company identifier.
        fiscal_year (int): 4-digit year, e.g. ``2016``.
        line_label (str): Exact label such as ``"Research and Development Expense"``.

    Returns:
        float: Amount expressed in millions of the statement currency.
    """

    return get_line_item_value(company_id, fiscal_year, line_label)


@_make_tool
def sum_quarterly_amount_tool(
    company_id: int,
    fiscal_year: int,
    line_label: str,
) -> float:  # noqa: D401
    """Sum quarterly amounts for a given line label across all four quarters.

    Args:
        company_id (int): Company identifier.
        fiscal_year (int): Fiscal year.
        line_label (str): Supported: ``"Research and Development Expense"``.

    Returns:
        float: Total amount (in millions) across Q1-Q4.
    """

    return sum_quarterly_amount(company_id, fiscal_year, line_label)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401
    """Compute percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline figure.
        new_value (float): Current or comparative figure.

    Returns:
        float: Percentage change where a negative value indicates a decrease.
    """

    return calculate_percentage_change(old_value, new_value)

# ---------------------------------------------------------------------------
# The list consumed by agent_runner.py
# ---------------------------------------------------------------------------
TOOLS = [
    list_companies_tool,
    find_company_id_tool,
    list_statement_years_tool,
    get_line_item_value_tool,
    sum_quarterly_amount_tool,
    calculate_percentage_change_tool,
]
