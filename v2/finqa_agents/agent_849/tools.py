import sqlite3
from pathlib import Path
from typing import List, Dict, Any

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#######################################################################
# Utility helpers (internal)                                           #
#######################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a *new* connection to the synthetic finance database."""
    # Using isolation_level=None gives us auto‐commit mode — simple & safe
    return sqlite3.connect(str(_DB_PATH), isolation_level=None)

#######################################################################
# Public Tooling API                                                   #
#######################################################################


def list_stock_tickers() -> List[str]:
    """
    Return a list of the ticker symbols that are present in the synthetic
    finance database.

    Example output: ["DISCB", "SP500"]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT ticker FROM stocks ORDER BY ticker;")
        return [row[0] for row in cur.fetchall()]


def get_stock_full_name(ticker: str) -> str:
    """
    Given a ticker symbol (e.g. "DISCB" or "SP500"), return the full
    descriptive name of that security/index.  If the ticker is unknown the
    function raises a ValueError.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM stocks WHERE ticker = ?;", (ticker,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown ticker: {ticker}")
        return row[0]


def get_latest_reporting_date() -> str:
    """
    Return the most recent (maximum) date for which cumulative return data are
    available in the database, formatted as an ISO date string (YYYY-MM-DD).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT MAX(date) FROM cumulative_returns;")
        (max_date,) = cur.fetchone()
        return max_date


def get_cumulative_return_on_date(ticker: str, date: str) -> float:
    """
    Retrieve the cumulative total return *index* for the given security
    identified by its `ticker` on the specified `date` (YYYY-MM-DD).

    The value is expressed with 2013-12-31 normalised to 100.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cr.cumulative_return
              FROM cumulative_returns cr
              JOIN stocks s ON s.stock_id = cr.stock_id
             WHERE s.ticker = ? AND cr.date = ?;
            """,
            (ticker, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No cumulative return found for ticker {ticker} on date {date}"
            )
        return float(row[0])
