from __future__ import annotations

"""tool_proxy.py
A *thin* adapter layer that exposes the domain-specific helper functions
contained in `tools_augmented.py` as **smolagents-compatible** tools.

The `agent_runner.py` script simply imports the list `TOOLS` defined below and
feeds it to a `smolagents.ToolCallingAgent`.  Each wrapper declared here:

1. Calls the underlying helper in `tools_augmented.py`.
2. Has a Google-style docstring so that *smolagents* can auto-generate the JSON
   schema required for function-calling LLMs.
3. Is decorated with `@_make_tool`, turning the function into a
   `smolagents.Tool` object.

No additional logic is introduced – these wrappers exist solely to satisfy the
interface expected by *smolagents*.
"""

from typing import List, Tuple, Dict, Optional

from smolagents.tools import tool as _make_tool

from tools_augmented import (
    list_companies,
    get_company_by_ticker,
    get_programs_for_company_in_period,
    quarter_months,
    get_monthly_stat,
    calculate_amount_spent,
    get_daily_transactions,  # deliberately superfluous for the optimal path
)

###############################################################################
#                            Tool-wrapper functions                           #
###############################################################################


@_make_tool
def list_companies_tool() -> List[Tuple[int, str, str]]:
    """Return basic metadata for every company in the dataset.

    Returns:
        A list of triples `(company_id, ticker, name)` sorted by `company_id`.
    """
    return list_companies()


@_make_tool
def get_company_by_ticker_tool(ticker: str) -> Tuple[int, str]:
    """Fetch company metadata for the specified *ticker*.

    Args:
        ticker: Stock-market ticker symbol (e.g., ``"PNC"``).

    Returns:
        A tuple `(company_id, name)` associated with the ticker.
    """
    return get_company_by_ticker(ticker)


@_make_tool
def get_programs_for_company_in_period_tool(
    company_id: int, period_start: str, period_end: str
) -> List[int]:
    """List share-repurchase programme IDs active in a date window.

    Args:
        company_id: The numeric identifier returned by
            `get_company_by_ticker_tool`.
        period_start: Inclusive start date in ISO ``YYYY-MM-DD`` format.
        period_end:   Inclusive end   date in ISO ``YYYY-MM-DD`` format.

    Returns:
        A list of integer programme IDs active at any time in the window.
    """
    return get_programs_for_company_in_period(
        company_id, period_start=period_start, period_end=period_end
    )


@_make_tool
def quarter_months_tool(year: int, quarter: int) -> List[str]:
    """Return the three month strings that compose the specified quarter.

    Args:
        year:    Calendar year (e.g., ``2016``).
        quarter: Quarter number (1, 2, 3, or 4).

    Returns:
        A list like ``["YYYY-MM", "YYYY-MM", "YYYY-MM"]``.
    """
    return quarter_months(year, quarter)


@_make_tool
def get_monthly_stat_tool(program_id: int, month: str) -> Tuple[float, float]:
    """Retrieve `(shares_thousands, average_price)` for a programme & month.

    Args:
        program_id: Identifier of the repurchase programme.
        month:      Month in ISO ``YYYY-MM`` format (e.g., ``"2016-10"``).

    Returns:
        A tuple *(shares_in_thousands, average_price_usd)*.
    """
    return get_monthly_stat(program_id, month)


@_make_tool
def calculate_amount_spent_tool(shares_thousands: float, average_price: float) -> float:
    """Compute cash outflow (in **thousands of dollars**).

    Args:
        shares_thousands: Number of shares repurchased, **in thousands**.
        average_price:    Average price per share in USD.

    Returns:
        Dollars (in thousands) spent for the month.
    """
    return calculate_amount_spent(shares_thousands, average_price)


# ---------------------------------------------------------------------------
# Optional / distractor tool – not required for the canonical reasoning path
# ---------------------------------------------------------------------------
@_make_tool
def get_daily_transactions_tool(
    program_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Tuple[str, int, float]]:
    """Return granular trade-level repurchase data.

    Args:
        program_id: Identifier of the repurchase programme.
        start_date: Optional minimum trade date (inclusive) in ``YYYY-MM-DD``.
        end_date:   Optional maximum trade date (inclusive) in ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(trade_date, shares, price)`` sorted by date.
    """
    return get_daily_transactions(program_id, start_date=start_date, end_date=end_date)

###############################################################################
#                                Tool list                                   #
###############################################################################

TOOLS = [
    list_companies_tool,
    get_company_by_ticker_tool,
    get_programs_for_company_in_period_tool,
    quarter_months_tool,
    get_monthly_stat_tool,
    calculate_amount_spent_tool,
    get_daily_transactions_tool,  # intentional noise
]
