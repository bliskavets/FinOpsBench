from __future__ import annotations

"""tool_proxy.py
~~~~~~~~~~~~~~~~~~
A very small shim whose only job is to expose the *real* helper functions that
live in ``tools_augmented.py`` as *smolagents*-compatible tools.  The heavy
lifting is already done inside ``tools_augmented``, we merely

    1. import the underlying helper, and
    2. decorate a thin wrapper with ``@_make_tool`` so that *smolagents* can
       discover its signature / docstring.

Finally, we collect every wrapper into the list ``TOOLS`` – exactly what
``agent_runner.py`` expects to import.
"""

from typing import Dict, List, Optional

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Bring in the *core* helpers required to solve the task at hand
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_option_assumption_value,
    get_year_end_trading_date,
    get_closing_price_on_date,
    compute_dividend_per_share,
    # ––––– supplementary / distraction helpers –––––
    list_all_metrics_for_year,
    is_market_holiday,
    get_average_closing_price,
)

###############################################################################
#                        ──────────  WRAPPERS  ──────────
###############################################################################
# Each helper is wrapped with the @_make_tool decorator so that the *smolagents*
# runtime can call it.  Google-style docstrings are provided because the
# decorator validates that every parameter is documented.
###############################################################################


@_make_tool
def get_option_assumption_value_tool(year: int, metric_name: str) -> float:
    """Return the numeric value of a given option-pricing *metric*.

    Args:
        year: Four-digit fiscal year (e.g. ``2010``).
        metric_name: Name of the metric (case-insensitive) such as
            ``"dividend_yield"`` or ``"volatility"``.

    Returns:
        The metric's value expressed as a float.  Example: requesting
        ``(2010, "dividend_yield")`` yields ``0.7`` (i.e. 0.7 %).
    """
    return get_option_assumption_value(year, metric_name)


@_make_tool
def get_year_end_trading_date_tool(year: int) -> str:
    """Return the final trading date (YYYY-MM-DD) recorded for *year*.

    Args:
        year: Calendar year of interest (e.g. ``2010``).

    Returns:
        ISO-formatted string for the last trading day present in
        ``stock_prices`` – weekends/holidays excluded.
    """
    return get_year_end_trading_date(year)


@_make_tool
def get_closing_price_on_date_tool(date_str: str) -> float:
    """Return the stock's closing price for a specific date.

    Args:
        date_str: Date in ISO ``YYYY-MM-DD`` format.

    Returns:
        Closing price in USD as stored in the synthetic database.
    """
    return get_closing_price_on_date(date_str)


@_make_tool
def compute_dividend_per_share_tool(stock_price: float, dividend_yield_pct: float) -> float:
    """Compute dividend per share using price and yield.

    Args:
        stock_price: Share price in USD.
        dividend_yield_pct: Dividend yield expressed as a *percentage* – pass
            ``0.7`` for 0.7 %.

    Returns:
        Dividend per share rounded to two decimal places.
    """
    return compute_dividend_per_share(stock_price, dividend_yield_pct)

# ---------------------------------------------------------------------------
#           Supplementary / noise tools – not needed for the answer
# ---------------------------------------------------------------------------


@_make_tool
def list_all_metrics_for_year_tool(year: int) -> Dict[str, float]:
    """Return *all* option-assumption metrics for the supplied year.

    Args:
        year: Fiscal year.

    Returns:
        A mapping from ``metric_name`` to numeric value.
    """
    return list_all_metrics_for_year(year)


@_make_tool
def is_market_holiday_tool(date_str: str) -> bool:
    """Tell whether ``date_str`` appears in the *holidays* table.

    Args:
        date_str: ISO ``YYYY-MM-DD`` date.

    Returns:
        ``True`` if the date is a recorded market holiday, else ``False``.
    """
    return is_market_holiday(date_str)


@_make_tool
def get_average_closing_price_tool(year: int) -> float:
    """Return the average closing price during a given year.

    Args:
        year: Calendar year.

    Returns:
        Average closing price (USD).  If no data are available the function
        returns ``nan`` so the JSON schema remains consistent.
    """
    avg: Optional[float] = get_average_closing_price(year)
    return float(avg) if avg is not None else float("nan")

###############################################################################
#                              Aggregated list
###############################################################################

TOOLS: List = [
    # Essential tools
    get_option_assumption_value_tool,
    get_year_end_trading_date_tool,
    get_closing_price_on_date_tool,
    compute_dividend_per_share_tool,
    # Extras / distractors
    list_all_metrics_for_year_tool,
    is_market_holiday_tool,
    get_average_closing_price_tool,
]
