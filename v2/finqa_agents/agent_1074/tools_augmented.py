"""
Augmented tool-set exposing *indirect* access paths to the facts that are
necessary (and plenty that are unnecessary) to compute the 2010 dividend per
share.  No function grants blanket SQL freedom – each tool is a narrowly scoped
abstraction on top of the underlying SQLite database created by
synthetic_db_generator_augmented.py.

The intended multi-hop solution path is:
    1. yield_pct = get_option_assumption_value(2010, "dividend_yield")
    2. yend_date = get_year_end_trading_date(2010)
    3. price = get_closing_price_on_date(yend_date)
    4. dividend = compute_dividend_per_share(price, yield_pct)

The file also contains several decoy helpers which an unwary agent might call
without real benefit – these add combinatorial complexity.
"""

from __future__ import annotations
import os
import sqlite3
from datetime import datetime
from typing import Dict, Optional

# ---------------------------------------------------------------------------
# DB helpers
# ---------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the synthetic finance DB."""
    # `check_same_thread=False` allows use from arbitrary threads (handy for
    # tool-calling frameworks that employ ThreadPools).
    return sqlite3.connect(_DB_PATH, check_same_thread=False)

# ---------------------------------------------------------------------------
# Core TOOLS (sufficient to answer the task)
# ---------------------------------------------------------------------------

def get_option_assumption_value(year: int, metric_name: str) -> float:
    """Return the *value* of *metric_name* for the specified fiscal *year*.

    Example:  get_option_assumption_value(2010, "dividend_yield")  ->  0.7
    Raises ValueError if the metric/year combo is missing.
    """
    metric_name = metric_name.lower()
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT value
              FROM option_assumptions
             WHERE year = ? AND metric_name = ?
            """,
            (year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No assumption '{metric_name}' found for year {year}")
        return float(row[0])


def get_year_end_trading_date(year: int) -> str:
    """Return the final *trading* date (YYYY-MM-DD) recorded for *year*.

    Trading dates exclude weekends and holidays as seen in the *stock_prices*
    table.  This function looks for the maximum `trade_date` that starts with
    the given year.
    """
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT MAX(trade_date)
              FROM stock_prices
             WHERE substr(trade_date, 1, 4) = ?
            """,
            (str(year),),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No trading data for year {year}")
        return row[0]


def get_closing_price_on_date(date_str: str) -> float:
    """Return the *closing_price* from *stock_prices* for the given ISO date."""
    # Basic sanity check – helps prevent an agent from passing nonsense.
    try:
        datetime.fromisoformat(date_str)
    except ValueError as exc:
        raise ValueError(f"date_str must be ISO yyyy-mm-dd, got {date_str!r}") from exc

    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT closing_price
              FROM stock_prices
             WHERE trade_date = ?
            """,
            (date_str,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No price information for {date_str}")
        return float(row[0])


def compute_dividend_per_share(stock_price: float, dividend_yield_pct: float) -> float:
    """Compute dividend per share given *stock_price* and yield percentage.

    Returned value is rounded to 2 decimal places (typical reporting format).
    """
    if stock_price is None:
        raise ValueError("stock_price must be provided and non-None")
    dividend = stock_price * (dividend_yield_pct / 100.0)
    return round(dividend, 2)

# ---------------------------------------------------------------------------
# Supplementary / Decoy TOOLS (not needed but might look tempting)
# ---------------------------------------------------------------------------

def list_all_metrics_for_year(year: int) -> Dict[str, float]:
    """Return a dict of *all* option assumption metrics for the given year."""
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT metric_name, value
              FROM option_assumptions
             WHERE year = ?
            """,
            (year,),
        )
        return {metric: float(val) for metric, val in cur.fetchall()}


def is_market_holiday(date_str: str) -> bool:
    """Return True if *date_str* is listed in the *holidays* table, else False."""
    with _get_connection() as con:
        cur = con.execute(
            "SELECT 1 FROM holidays WHERE holiday_date = ? LIMIT 1", (date_str,)
        )
        return cur.fetchone() is not None


def get_average_closing_price(year: int) -> Optional[float]:
    """Return the average daily closing price for *year* (utility statistic)."""
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT AVG(closing_price)
              FROM stock_prices
             WHERE substr(trade_date, 1, 4) = ?
            """,
            (str(year),),
        )
        row = cur.fetchone()
        return float(row[0]) if row and row[0] is not None else None
