import sqlite3
from functools import lru_cache
from typing import List, Dict

DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached connection object to the local SQLite DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Database-driven tools
# ---------------------------------------------------------------------------

def get_healthcare_trend_rate_next_year(year: int) -> float:
    """Return the assumed health-care cost trend rate *for next year* for the
    given calendar year.

    Example: If year==2017 this returns 7.50 (representing 7.50%).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM TrendRates
        WHERE year = ? AND rate_type = 'next_year'
        LIMIT 1;
        """,
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No next-year trend-rate found for year {year}")
    return float(row[0])


def list_available_years_for_next_year_rate() -> List[int]:
    """Return a list of years for which a *next year* health-care trend rate is stored."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM TrendRates
        WHERE rate_type = 'next_year'
        ORDER BY year;
        """
    )
    return [int(row[0]) for row in cur.fetchall()]

# ---------------------------------------------------------------------------
# Pure-python helper tools (no DB access)
# ---------------------------------------------------------------------------

def calculate_percentage_point_difference(later_rate: float, earlier_rate: float) -> float:
    """Return the difference (later_rate - earlier_rate) rounded to two decimals."""
    return round(later_rate - earlier_rate, 2)
