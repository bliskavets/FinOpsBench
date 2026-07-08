from __future__ import annotations

"""Proxy layer exposing the financial-analysis helpers in *tools_augmented.py*
through smolagents’ @_make_tool decorator so that they can be consumed by
`agent_runner.py` without importing the full agent implementation.

Every wrapper does **nothing** but forward the call to the canonical helper in
`tools_augmented` while providing a clean, self-contained docstring so that the
LLM knows how and when to invoke it.
"""

from typing import List, Tuple

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies as _list_companies,
    get_balance_sheet_value as _get_balance_sheet_value,
    get_exchange_rate as _get_exchange_rate,
    convert_to_usd as _convert_to_usd,
    calculate_percentage_change as _calculate_percentage_change,
    get_average_liabilities as _get_average_liabilities,  # decoy / distraction
)

###############################################################################
# Wrapper definitions (decorate with @_make_tool)                            #
###############################################################################


@_make_tool
def list_companies() -> List[str]:
    """Return **all** company names stored in the synthetic finance database.

    Useful for exploration steps when the agent does not yet know the correct
    spelling of a company (e.g. "Snap-on").

    Returns:
        list[str]: Distinct company names (case preserved).
    """

    return _list_companies()


@_make_tool
def get_balance_sheet_value(company: str, year: int, line_item: str) -> Tuple[float, str]:
    """Retrieve a raw balance-sheet amount for a given company/year/line-item.

    Args:
        company: Exact company name (case-insensitive), e.g. "Snap-on".
        year: Fiscal year of interest, e.g. 2007.
        line_item: Balance-sheet line item such as "total current liabilities".

    Returns:
        Tuple (amount_in_millions, ISO_currency_code).
    """

    return _get_balance_sheet_value(company, year, line_item)


@_make_tool
def get_exchange_rate(currency: str, year: int) -> float:
    """Return the currency-to-USD exchange rate for the specified fiscal year.

    Args:
        currency: Three-letter ISO currency code (e.g. "EUR", "GBP").
        year: Fiscal year (e.g. 2007).

    Returns:
        float: Rate such that *foreign_amount × rate = USD amount*.
    """

    return _get_exchange_rate(currency, year)


@_make_tool
def convert_to_usd(amount: float, exchange_rate: float) -> float:
    """Convert a monetary amount from its source currency into USD.

    Args:
        amount: Amount expressed in the source currency (millions).
        exchange_rate: FX rate as returned by ``get_exchange_rate``.

    Returns:
        Equivalent amount in USD (millions), rounded to four decimals.
    """

    return _convert_to_usd(amount, exchange_rate)


@_make_tool
def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The result is rounded to one decimal place; a negative figure signifies a
    decrease, a positive figure an increase.

    Args:
        new_value: Current or more recent numeric value.
        old_value: Baseline or prior numeric value.

    Returns:
        float: Percentage change, rounded to one decimal place.
    """

    return _calculate_percentage_change(new_value, old_value)


###############################################################################
# Optional / decoy tool – kept for parity with full agent implementation      #
###############################################################################


@_make_tool
def get_average_liabilities(company: str) -> float:
    """Return the *average* of a company’s total current liabilities.

    This tool is **not** needed for the target question but is provided to
    mirror the original augmented environment and to potentially distract the
    agent, just like in the reference implementation.

    Args:
        company: Exact company name (case-insensitive).

    Returns:
        float: Average total current liabilities (USD millions).
    """

    return _get_average_liabilities(company)


###############################################################################
# Export list expected by agent_runner.py                                     #
###############################################################################

TOOLS = [
    list_companies,
    get_balance_sheet_value,
    get_exchange_rate,
    convert_to_usd,
    calculate_percentage_change,
    get_average_liabilities,  # deliberate distraction
]
