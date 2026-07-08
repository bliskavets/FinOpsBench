import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# -------------------- Internal helper -------------------- #

def _query_db(query: str, params: tuple = ()):  # helper to run a read-only query
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ------------------------- Tools ------------------------- #

def get_total_shares_repurchased_for_year(year: int) -> int:
    """Return the total number of shares the company repurchased in the given year."""
    shares = _query_db(
        "SELECT total_shares FROM yearly_repurchases WHERE year = ?", (year,)
    )
    if shares is None:
        raise ValueError(f"No yearly repurchase data for {year}")
    return int(shares)


def get_monthly_share_repurchase(year: int, month: str) -> int:
    """Return the number of shares repurchased in a specific month of the year.

    Month must be the three-letter English month abbreviation with an
    initial capital (e.g. "Oct", "Nov").
    """
    shares = _query_db(
        "SELECT shares FROM monthly_repurchases WHERE year = ? AND month = ?",
        (year, month),
    )
    if shares is None:
        raise ValueError(f"No monthly repurchase data for {month} {year}")
    return int(shares)


def list_q4_months() -> List[str]:
    """Return the list of month abbreviations that constitute the fourth quarter."""
    return ["Oct", "Nov", "Dec"]