from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
This file exposes the **exact same** functionality found in *tools_augmented.py*
so that HuggingFace’s *smolagents* `ToolCallingAgent` can discover the tools via
introspection and JSON-schema extraction.

Each public helper from *tools_augmented.py* is wrapped with the
`@smolagents.tools.tool` decorator.  The wrappers only forward the call and
re-export a clean docstring that is easy for the schema generator to parse.
"""

from typing import List, Tuple, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_investments_by_target as _list_investments_by_target,
    get_stake_percentage_by_investment as _get_stake_percentage_by_investment,
    get_investment_amount as _get_investment_amount,
    convert_to_usd as _convert_to_usd,
    calculate_total_enterprise_value as _calculate_total_enterprise_value,
    list_companies_invested_by as _list_companies_invested_by,
    get_average_stake_percentage_for_investor as _get_average_stake_percentage_for_investor,
)

###############################################################################
# Core analytical tools (required to solve the task)
###############################################################################

@_make_tool
def list_investments_by_target_tool(target_company_name: str) -> List[int]:
    """Return all investment IDs where *target_company_name* was the acquisition target.

    Args:
        target_company_name: Exact name of the company that was acquired.

    Returns:
        A list (possibly empty) containing integer ``investment_id`` values.
    """
    return _list_investments_by_target(target_company_name)


@_make_tool
def get_stake_percentage_by_investment_tool(investment_id: int) -> Optional[float]:
    """Return the equity stake percentage associated with *investment_id*.

    Args:
        investment_id: Unique identifier of the investment record.

    Returns:
        Percentage stake (e.g., ``26.0``) or ``None`` if the record is missing.
    """
    return _get_stake_percentage_by_investment(investment_id)


@_make_tool
def get_investment_amount_tool(investment_id: int) -> Optional[Tuple[float, str]]:
    """Return the purchase amount and currency for a given investment.

    Args:
        investment_id: Unique identifier of the investment record.

    Returns:
        Tuple ``(amount, currency_code)`` where *amount* is a ``float`` and
        *currency_code* is an ISO currency string (e.g., "USD").  Returns
        ``None`` if the data is incomplete or the ID is unknown.
    """
    return _get_investment_amount(investment_id)


@_make_tool
def convert_to_usd_tool(amount: float, currency_code: str) -> Optional[float]:
    """Convert *amount* from *currency_code* into USD using stored FX rates.

    Args:
        amount: Numeric amount denominated in *currency_code*.
        currency_code: ISO 4217 currency code matching *amount* (e.g., "EUR").

    Returns:
        USD equivalent as ``float`` or ``None`` if the currency is not found.
    """
    return _convert_to_usd(amount, currency_code)


@_make_tool
def calculate_total_enterprise_value_tool(price_million_usd: float, stake_percent: float) -> float:
    """Compute the implied total enterprise value (TEV).

    Formula: ``TEV = price_million_usd / (stake_percent / 100)``

    Args:
        price_million_usd: Purchase price expressed in *millions of USD*.
        stake_percent: Percentage stake the price corresponds to.

    Returns:
        Implied TEV (in millions of USD).
    """
    return _calculate_total_enterprise_value(price_million_usd, stake_percent)

###############################################################################
# Additional / distractor tools – not necessary for the optimal answer but
# provided for completeness and potential future tasks.
###############################################################################

@_make_tool
def list_companies_invested_by_tool(investor_company_name: str) -> List[str]:
    """List all unique target companies backed by *investor_company_name*.

    Args:
        investor_company_name: Exact name of the investor entity.

    Returns:
        Alphabetically-sorted list of company names.
    """
    return _list_companies_invested_by(investor_company_name)


@_make_tool
def get_average_stake_percentage_for_investor_tool(investor_company_name: str) -> Optional[float]:
    """Return the investor’s *average* stake percentage across all deals.

    Args:
        investor_company_name: Exact name of the investor entity.

    Returns:
        Average stake percentage as ``float`` or ``None`` if the investor has
        no recorded investments.
    """
    return _get_average_stake_percentage_for_investor(investor_company_name)

###############################################################################
# Public list consumed by agent_runner.py
###############################################################################

TOOLS = [
    list_investments_by_target_tool,
    get_stake_percentage_by_investment_tool,
    get_investment_amount_tool,
    convert_to_usd_tool,
    calculate_total_enterprise_value_tool,
    list_companies_invested_by_tool,                 # distractor
    get_average_stake_percentage_for_investor_tool,  # distractor
]

__all__ = ["TOOLS"]