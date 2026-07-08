from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~
A thin *adapter* layer that exposes the lower-level functions defined in
`tools_augmented.py` as *smolagents*-compatible tools.  The wrappers add the
JSON-schema friendly docstrings required by the framework while keeping the
business logic unchanged.

The public surface is a single variable – ``TOOLS`` – which is the list of
wrapped callables consumed by *agent_runner.py* when it instantiates the
``ToolCallingAgent``.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw domain functions that do the heavy lifting
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id_by_name,
    get_quarterly_tax_benefit_balance,
    compute_percentage_change,
    format_as_percent,
    list_companies,
    get_yearly_average_tax_benefit,
    get_company_name_by_ticker,
)

###############################################################################
# 1.  Core tool wrappers – required for the optimal reasoning chain
###############################################################################


@_make_tool
def get_company_id_by_name_tool(company_name: str) -> int:  # noqa: D401
    """Return the *company_id* associated with ``company_name``.

    Args:
        company_name: Canonical legal name of the company (e.g. "Aon").

    Returns:
        Integer primary key used internally in the database.
    """

    return get_company_id_by_name(company_name)


@_make_tool
def get_quarterly_tax_benefit_balance_tool(company_id: int, year: int, quarter: int) -> float:  # noqa: E501,D401
    """Retrieve the quarter-end balance of unrecognised tax benefits.

    Args:
        company_id: Internal identifier of the company.
        year: Four-digit calendar year (e.g. 2009).
        quarter: Quarter number **1 – 4**.

    Returns:
        Balance for the specified period expressed in *millions* of USD.
    """

    return get_quarterly_tax_benefit_balance(company_id, year, quarter)


@_make_tool
def compute_percentage_change_tool(previous_value: float, current_value: float) -> float:  # noqa: D401,E501
    """Compute the percentage change between two numeric values.

    Args:
        previous_value: Baseline value (denominator).
        current_value:  New value whose change is being measured.

    Returns:
        ``(current − previous) / previous × 100``.  Negative ⇒ decrease.
    """

    return compute_percentage_change(previous_value, current_value)


@_make_tool
def format_as_percent_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Human-readable formatting for a numeric percentage.

    Args:
        value:     Numeric percentage value (e.g. -10.523).
        decimals:  Digits after the decimal point (default: **1**).

    Returns:
        String such as "-10.5%".
    """

    return format_as_percent(value, decimals)

###############################################################################
# 2.  Auxiliary / distraction tool wrappers – not required for the answer
###############################################################################


@_make_tool
def list_companies_tool() -> List[Tuple[int, str, str]]:  # noqa: D401
    """List all companies contained in the synthetic finance database.

    Returns:
        A list of tuples ``(company_id, name, ticker)``, sorted by *company_id*.
    """

    return list_companies()


@_make_tool
def get_yearly_average_tax_benefit_tool(company_id: int, year: int) -> float:  # noqa: D401,E501
    """Return the arithmetic mean of the four quarterly balances for *year*.

    Args:
        company_id: Internal identifier of the company.
        year:       Four-digit calendar year.

    Returns:
        Average balance (millions USD) across all four quarters.
    """

    return get_yearly_average_tax_benefit(company_id, year)


@_make_tool
def get_company_name_by_ticker_tool(ticker: str) -> str:  # noqa: D401
    """Resolve a stock-exchange ``ticker`` to the company’s legal name.

    Args:
        ticker: Stock symbol such as "AON".

    Returns:
        Canonical company name (e.g. "Aon").
    """

    return get_company_name_by_ticker(ticker)

###############################################################################
# 3.  Public export – the list consumed by *agent_runner.py*
###############################################################################

TOOLS = [
    # Core tools
    get_company_id_by_name_tool,
    get_quarterly_tax_benefit_balance_tool,
    compute_percentage_change_tool,
    format_as_percent_tool,
    # Auxiliary tools
    list_companies_tool,
    get_yearly_average_tax_benefit_tool,
    get_company_name_by_ticker_tool,
]

__all__ = ["TOOLS"]