import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # all tools connect to the same local file


def _query_db(query: str, params: tuple = ()):  # helper, kept private
    """Internal helper that executes a single SELECT statement and returns all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_available_years() -> List[int]:
    """
    Return all fiscal years for which the firm has disclosed a Total Gain/(Loss) figure
    related to financial assets & liabilities measured at fair value under the
    fair-value-option.  The years are sorted in ascending order.
    """
    rows = _query_db("SELECT year FROM gains_losses_fvo ORDER BY year ASC")
    return [r[0] for r in rows]


def get_total_gain_loss_by_year(year: int) -> int:
    """
    Given a fiscal year (e.g., 2018), return the disclosed total gain/(loss) in
    millions of dollars for all financial assets & liabilities measured at fair
    value under the fair-value-option.  A negative value represents an overall
    loss while a positive value represents a gain.
    """
    rows = _query_db(
        "SELECT total_amount FROM gains_losses_fvo WHERE year = ?", (year,)
    )
    if not rows:
        raise ValueError(f"No data found for year {year}")
    return rows[0][0]  # integer