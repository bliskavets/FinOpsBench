"""tools.py

A curated set of **TOOLS** that an agent can invoke to retrieve the pieces of
information required to answer the question:
    "What is the growth rate in the price of shares from the highest value
     during the quarter ended December 31, 2007 and the closing price on
     February 29, 2008?"

The tools deliberately offer *piecemeal* access so that solving the task
requires more than one step (at least two database look-ups followed by a
numerical computation).
"""

import sqlite3
from typing import Tuple, Optional
from pathlib import Path

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###########################
# Low-level helper (private)
###########################

def _get_connection():
    """Return a read-only SQLite connection to the synthetic database."""
    # The URI trick opens the database in read-only mode; if the file is not
    # present it will raise, which is fine for our purposes.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###########################
# Public tools (visible to the agent)
###########################

def fetch_quarter_high(year: int, quarter: str) -> Optional[float]:
    """Return the *high* share price recorded for a given reporting quarter.

    Parameters
    ----------
    year: int
        The fiscal year (e.g. 2007).
    quarter: str
        One of 'Q1', 'Q2', 'Q3', 'Q4'.  Case-insensitive.

    Returns
    -------
    float | None
        The high price for that quarter or `None` if not found.
    """
    q = quarter.upper()
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT high FROM quarter_prices
            WHERE year = ? AND UPPER(quarter) = ?
            LIMIT 1;
            """,
            (year, q),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def fetch_daily_close(trade_date: str) -> Optional[float]:
    """Return the closing share price for a particular calendar date.

    Parameters
    ----------
    trade_date: str
        The date in ISO format YYYY-MM-DD (e.g. '2008-02-29').

    Returns
    -------
    float | None
        The closing price for that day or `None` if the date is not present.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT close FROM closing_prices
            WHERE trade_date = ?
            LIMIT 1;
            """,
            (trade_date,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def percentage_change(from_price: float, to_price: float, round_to: int = 1) -> str:
    """Compute the percentage change from `from_price` to `to_price`.

    The sign convention matches financial reporting: a positive value means the
    price went *up*; a negative value means it went *down*.

    Parameters
    ----------
    from_price: float
        The initial price (denominator).
    to_price: float
        The final price (numerator).
    round_to: int, default 1
        Number of decimal places for rounding.

    Returns
    -------
    str
        The percentage change formatted with a trailing '%' sign, e.g. '-17.4%'.
    """
    if from_price == 0:
        raise ValueError("from_price cannot be zero when computing percentage change")

    pct = ((to_price - from_price) / from_price) * 100.0
    pct_rounded = round(pct, round_to)
    # Keep the sign as is; add the percent symbol.
    return f"{pct_rounded}%"