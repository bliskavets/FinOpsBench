import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Return a SQLite connection to the finance DB."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_available_years_interest_penalties() -> List[int]:
    """Return a sorted list of fiscal years for which the database contains
    liabilities for estimated interest and penalties on unrecognised tax
    benefits.  Years are expressed as four-digit integers (e.g. 2013).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM interest_penalties ORDER BY year")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_interest_penalties_for_year(year: int) -> Optional[float]:
    """Return the interest & penalties amount (in millions of USD) recorded for
    the given fiscal year.  If the database has no data for *year*, returns
    None.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM interest_penalties WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    return float(row[0]) if row else None
