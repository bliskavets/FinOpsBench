from __future__ import annotations

"""tool_proxy.py – expose the domain-specific helper functions contained in
`tools_augmented.py` as *smolagents* Tool objects.

Each helper is wrapped with the `@_make_tool` decorator which transforms a
plain Python function into an object that the `ToolCallingAgent` can invoke.
The list `TOOLS` is what `agent_runner.py` imports.
"""

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    get_company_ticker_from_name,
    list_available_line_items,
    get_financial_item_amount,
    calculate_percentage_change,
    get_operating_expenses,  # intentionally exposed as a decoy
)

###############################################################################
# Wrapper functions – docstrings MUST describe every argument so that the     #
# `smolagents` JSON-schema generator succeeds.                                #
###############################################################################


@_make_tool
def get_company_ticker_from_name_tool(company_name: str) -> str:  # noqa: D401
    """Return the stock-ticker symbol that corresponds to *company_name*.

    Args:
        company_name: Full legal company name, case-insensitive
            (e.g. "The Goldman Sachs Group, Inc.").

    Returns:
        The stock-ticker symbol registered in the synthetic database (e.g. "GS").
    """

    return get_company_ticker_from_name(company_name)


@_make_tool
def list_available_line_items_tool(ticker: str) -> List[str]:  # noqa: D401
    """List every income-statement line-item stored for *ticker*.

    Args:
        ticker: Stock-ticker symbol such as "GS".

    Returns:
        A list of distinct line-item labels available for the specified company.
    """

    return list_available_line_items(ticker)


@_make_tool
def get_financial_item_amount_tool(
    ticker: str,
    fiscal_year: int,
    item_name: str,
) -> float:  # noqa: D401,E501
    """Retrieve the reported amount (USD millions) for a specific line item.

    Args:
        ticker: Stock-ticker symbol, e.g. "GS".
        fiscal_year: Four-digit fiscal year (e.g. 2017).
        item_name: Exact income-statement line-item label (case-insensitive).

    Returns:
        Numeric amount expressed in millions of USD.
    """

    return get_financial_item_amount(ticker, fiscal_year, item_name)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline numeric value.
        new_value: New numeric value to compare against *old_value*.

    Returns:
        The percentage change rounded to one decimal place (e.g. 6.3).
    """

    return calculate_percentage_change(old_value, new_value)


@_make_tool
def get_operating_expenses_tool(ticker: str, fiscal_year: int) -> float:  # noqa: D401,E501
    """Return operating-expense amount (USD millions) for *ticker* and *fiscal_year*.

    Args:
        ticker: Stock-ticker symbol.
        fiscal_year: Four-digit fiscal year.

    Returns:
        Operating-expenses figure in millions of USD.
    """

    return get_operating_expenses(ticker, fiscal_year)

###############################################################################
# TOOLS list – imported by agent_runner.py                                    #
###############################################################################

TOOLS = [
    get_company_ticker_from_name_tool,
    list_available_line_items_tool,
    get_financial_item_amount_tool,
    calculate_percentage_change_tool,
    get_operating_expenses_tool,  # decoy – harmless to expose
]
