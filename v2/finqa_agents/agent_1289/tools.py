import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"


def _connect(db_path: Optional[str] = None):
    """Return a read-only SQLite connection to the synthetic finance db."""
    path = db_path or _DB_PATH
    # `uri=True` allows us to open the DB read-only so that agents cannot corrupt it.
    return sqlite3.connect(f"file:{path}?mode=ro", uri=True)


def get_shares_issued_by_year(year: int, db_path: Optional[str] = None) -> int:
    """
    Return the total number of shares issued in the specified year across all
    plans. The value is an integer (raw number of shares).
    """
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            """
            SELECT SUM(shares_issued) FROM share_issuances WHERE year = ?;
            """,
            (year,),
        )
        result = cur.fetchone()[0]
        if result is None:
            raise ValueError(f"No share issuance data found for year {year}.")
        return int(result)
    finally:
        conn.close()


def get_weighted_avg_price_by_year(year: int, db_path: Optional[str] = None) -> float:
    """
    Return the weighted-average issuance price per share (USD) for the specified
    year, averaged across all plans. If multiple plans exist for the year, a
    weighted average based on number of shares will be returned.
    """
    conn = _connect(db_path)
    try:
        cur = conn.execute(
            """
            SELECT shares_issued, weighted_avg_price FROM share_issuances WHERE year = ?;
            """,
            (year,),
        )
        rows = cur.fetchall()
        if not rows:
            raise ValueError(f"No price data found for year {year}.")
        total_shares = sum(r[0] for r in rows)
        total_cash = sum(r[0] * r[1] for r in rows)
        return total_cash / total_shares
    finally:
        conn.close()


def convert_to_millions(amount_dollars: float) -> float:
    """Convert a dollar amount to millions of dollars, rounded to one decimal."""
    return round(amount_dollars / 1_000_000, 1)
