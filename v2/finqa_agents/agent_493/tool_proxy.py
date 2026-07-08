"""tool_proxy.py
~~~~~~~~~~~~~~~~~~~
Expose the domain-specific helper functions from *tools_augmented.py* to the
`smolagents` runtime used in *agent_runner.py*.

Each public function in *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator so that it becomes a *Tool* object that an
LLM can invoke.  The decorated callables are collected into the TOOLS list,
which *agent_runner.py* imports when constructing its `ToolCallingAgent`.
"""

from __future__ import annotations

from typing import List

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_liquidity_account_types,
    get_liquidity_amount,
    list_income_statement_subcategories,
    get_income_statement_amount,
    get_interest_rate_sensitivity,
    compute_percentage,
)

###############################################################################
# Wrapper functions – one per underlying helper                              #
###############################################################################

@_make_tool
def list_liquidity_account_types_tool(year: int) -> List[str]:
    """Return the liquidity account types recorded for *year*.

    Args:
        year: Fiscal year (e.g., ``2016``).

    Returns:
        A list of distinct liquidity account-type strings, for example
        ``["cash", "cash_equiv", "marketable_sec"]``.
    """

    return list_liquidity_account_types(year)


@_make_tool
def get_liquidity_amount_tool(year: int, acct_type: str) -> float:
    """Return the amount (in millions USD) for one liquidity account row.

    Args:
        year: Fiscal year (e.g., ``2016``).
        acct_type: The liquidity account type, such as ``"cash"`` or
            ``"marketable_sec"``.

    Returns:
        Amount in millions of USD held in the specified account type during
        the given fiscal year.
    """

    return get_liquidity_amount(year, acct_type)


@_make_tool
def list_income_statement_subcategories_tool(year: int, category: str) -> List[str]:
    """List sub-categories within an income-statement *category* for *year*.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category: Top-level income-statement category such as
            ``"other_income"`` or ``"expense"``.

    Returns:
        A list of sub-category names present beneath *category* in the given
        fiscal year.
    """

    return list_income_statement_subcategories(year, category)


@_make_tool
def get_income_statement_amount_tool(year: int, category: str, subcategory: str) -> float:
    """Fetch the amount for a specific income-statement line item.

    Args:
        year: Fiscal year (e.g., ``2015``).
        category: High-level category (e.g., ``"other_income"``).
        subcategory: Sub-category within *category* (e.g.,
            ``"interest_income"``).

    Returns:
        Amount (in millions USD) recorded for the requested line item.
    """

    return get_income_statement_amount(year, category, subcategory)


@_make_tool
def get_interest_rate_sensitivity_tool(year: int, scenario: str) -> float:
    """Return the delta in interest expense for a given rate *scenario*.

    This function is primarily a distraction tool but is included to mirror the
    full augmented toolkit.

    Args:
        year: Fiscal year (e.g., ``2016``).
        scenario: Scenario descriptor such as ``"plus_100bp"`` or
            ``"minus_100bp"``.

    Returns:
        Change in interest expense (millions USD) under the specified rate
        scenario.
    """

    return get_interest_rate_sensitivity(year, scenario)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute *numerator* as a percentage of *denominator*.

    Args:
        numerator: The part value.
        denominator: The whole value.
        decimals: Number of decimal places for rounding (default **1**).

    Returns:
        The percentage value rounded to *decimals* decimal places.
    """

    return compute_percentage(numerator, denominator, decimals=decimals)

###############################################################################
# List of tools exported for agent_runner.py                                 #
###############################################################################

TOOLS = [
    list_liquidity_account_types_tool,
    get_liquidity_amount_tool,
    list_income_statement_subcategories_tool,
    get_income_statement_amount_tool,
    get_interest_rate_sensitivity_tool,
    compute_percentage_tool,
]