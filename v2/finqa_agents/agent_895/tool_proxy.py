from __future__ import annotations

"""Proxy module that exposes the augmented finance helpers as *smolagents* tools.

The `agent_runner.py` script expects a symbol called ``TOOLS`` – a list of
smolagents-compatible *tool objects*.  We therefore wrap the underlying helper
functions from ``tools_augmented.py`` with the ``@_make_tool`` decorator from
*smolagents* and export them in that list.  Each wrapper function contains a
fully-specified Google-style docstring so that *smolagents* can successfully
convert the signature to an OpenAI function-calling JSON schema.
"""

from typing import List, Dict, Any, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Import the raw helper functions that actually perform the calculations
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_repurchase_period_ids_overlapping_month,
    get_repurchase_summary,
    calculate_value_in_millions,
    aggregate_monthly_repurchase_value,
    get_closing_price,          # decoy
    list_treasury_transactions, # decoy
)

# ---------------------------------------------------------------------------
# Core tools – these are genuinely useful for the finance question
# ---------------------------------------------------------------------------

@_make_tool
def find_repurchase_period_ids_overlapping_month_tool(year: int, month: int) -> List[int]:
    """Return the *IDs* of share-repurchase periods overlapping a calendar month.

    Args:
        year: Four-digit calendar year, e.g. ``2012``.
        month: Calendar month in the range 1-12, e.g. ``12`` for December.

    Returns:
        A list of integer **period IDs** whose date range overlaps the
        specified calendar month.  These IDs can subsequently be fed into
        ``get_repurchase_summary_tool`` to obtain the numeric disclosure for
        each period.
    """
    return find_repurchase_period_ids_overlapping_month(year, month)


@_make_tool
def get_repurchase_summary_tool(period_id: int) -> Dict[str, Any]:
    """Fetch the disclosure metrics for a single share-repurchase period.

    Args:
        period_id: Numeric identifier of a repurchase period as returned by
            ``find_repurchase_period_ids_overlapping_month_tool``.

    Returns:
        A dictionary containing (at minimum) the following keys::

            {
              'shares_purchased': int,
              'average_price_per_share': float,
              'shares_purchased_program': int,
              'amount_available_millions': float,
            }
    """
    return get_repurchase_summary(period_id)


@_make_tool
def calculate_value_in_millions_tool(shares: int, average_price_per_share: float, rounding: int = 2) -> float:
    """Convert *shares × price* into a dollar amount expressed in millions.

    Args:
        shares: Number of shares that were repurchased.
        average_price_per_share: Average price (USD) paid per share during the
            period.
        rounding: Number of decimal places to round the result to.  Default is
            ``2``.

    Returns:
        Total cost of the repurchase block in **millions of USD**, rounded to
        the requested precision.
    """
    return calculate_value_in_millions(shares, average_price_per_share, rounding=rounding)


@_make_tool
def aggregate_monthly_repurchase_value_tool(year: int, month: int, rounding: int = 1) -> float:
    """Convenience helper – combined value of *all* repurchases in a month.

    Args:
        year: Four-digit calendar year (e.g. ``2012``).
        month: Calendar month between 1 and 12 inclusive.
        rounding: Decimal places to round the aggregated value to.  Default is
            ``1``.

    Returns:
        The aggregate dollar value **in millions** of every repurchase that
        occurred during the specified calendar month.
    """
    return aggregate_monthly_repurchase_value(year, month, rounding=rounding)

# ---------------------------------------------------------------------------
# Distractor / decoy tools – not needed for the optimal solution
# ---------------------------------------------------------------------------

@_make_tool
def get_closing_price_tool(trade_date: str) -> Optional[float]:
    """Look up the daily market closing price for the stock.

    Args:
        trade_date: ISO-formatted date string (``YYYY-MM-DD``).

    Returns:
        The closing share price on the specified date, or ``None`` if no data
        are available.  This information is *not* required to answer the main
        repurchase-value question – it is included purely as a distractor.
    """
    return get_closing_price(trade_date)


@_make_tool
def list_treasury_transactions_tool(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """List treasury-share issuances/repurchases between two dates (inclusive).

    Args:
        start_date: ISO date string marking the beginning of the range.
        end_date: ISO date string marking the end of the range.

    Returns:
        A list of dictionaries, each describing a treasury-share transaction.
        This tool is a *decoy* and is not necessary for computing the final
        answer to the main question.
    """
    return list_treasury_transactions(start_date, end_date)

# ---------------------------------------------------------------------------
# Public export – the list expected by `agent_runner.py`
# ---------------------------------------------------------------------------
TOOLS = [
    find_repurchase_period_ids_overlapping_month_tool,
    get_repurchase_summary_tool,
    calculate_value_in_millions_tool,
    aggregate_monthly_repurchase_value_tool,
    get_closing_price_tool,          # decoy
    list_treasury_transactions_tool, # decoy
]
