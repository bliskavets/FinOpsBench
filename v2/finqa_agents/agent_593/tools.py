import sqlite3
from functools import lru_cache
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default path; the evaluation harness sets it up before tool use

# ------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ------------------------------------------------------------

def _get_connection():
    """Return a cached connection object to the SQLite database."""
    # Using lru_cache so that the same connection is reused across calls.
    @lru_cache(maxsize=1)
    def _connect(path: str):
        return sqlite3.connect(path)

    return _connect(DB_PATH)


# ------------------------------------------------------------
# Public tool functions
# ------------------------------------------------------------

def fetch_closing_price_on_date(symbol: str, date: str) -> float:
    """Return the closing stock price for a given company *symbol* on a specific *date* (YYYY-MM-DD).

    Example:
        >>> fetch_closing_price_on_date("MKTX", "2015-02-20")
        78.97
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sp.closing_price
        FROM stock_prices sp
        JOIN companies c ON c.id = sp.company_id
        WHERE c.symbol = ? AND sp.date = ?
        LIMIT 1
        """,
        (symbol, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No closing price found for {symbol} on {date}")
    return float(row[0])


def fetch_holders_of_record_on_date(symbol: str, date: str) -> int:
    """Return the number of *holders of record* for the given company *symbol* on *date* (YYYY-MM-DD).

    Example:
        >>> fetch_holders_of_record_on_date("MKTX", "2015-02-20")
        28
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT hr.holders_count
        FROM holders_records hr
        JOIN companies c ON c.id = hr.company_id
        WHERE c.symbol = ? AND hr.date = ?
        LIMIT 1
        """,
        (symbol, date),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No holders record found for {symbol} on {date}")
    return int(row[0])


def list_all_company_symbols() -> List[str]:
    """Return a list of all ticker symbols present in the database.
    This tool is *not required* for the current question but is provided to mimic
    a realistic exploration environment.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT symbol FROM companies")
    return [row[0] for row in cur.fetchall()]