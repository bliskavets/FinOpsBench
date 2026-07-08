import sqlite3
from datetime import datetime
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Utility helpers (internal)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached connection object to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_fiscal_year_end_date(year: int) -> str:
    """
   Return the ISO-8601 date string that corresponds to the fiscal year-end used
    in the scenario (May 31st of the supplied calendar *year*).

    Example:
        >>> get_fiscal_year_end_date(2002)
        '2002-05-31'
    """
    return datetime(year, 5, 31).strftime("%Y-%m-%d")


def get_stock_value_on(date: str, ticker: str) -> float:
    """
    Look up the indexed stock value for a given *ticker* on the provided ISO
    *date* (YYYY-MM-DD).  The value represents the cumulative total return
    index (base = 100 on 2002-05-31 in this synthetic dataset).

    Parameters
    ----------
    date : str
        ISO date string (e.g. '2002-05-31').
    ticker : str
        Stock ticker symbol.  In this scenario the relevant ticker is 'GPN' for
        Global Payments, but the tool is generic.

    Returns
    -------
    float
        The indexed value for the specified security on the given date.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM stock_performance
        WHERE as_of = ? AND ticker = ?
        """,
        (date, ticker),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for ticker={ticker!r} on date={date!r} found.")
    return float(row[0])


def compute_percentage_return(start_value: float, end_value: float) -> str:
    """
    Compute the percentage rate of return between *start_value* and *end_value*.

    The result is formatted with one decimal place followed by a percent sign,
    matching the presentation style in the scenario (e.g. "-5.8%", "23.4%").
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute return")
    rate = (end_value - start_value) / start_value * 100
    return f"{rate:.1f}%"