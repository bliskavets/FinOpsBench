import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # all tools will look for the database at this path

# -------------------------------------------------
# Helper (internal – NOT exposed as a tool)
# -------------------------------------------------

def _query_single_value(sql: str, params: tuple = ()):  # internal helper
    """Run a query that returns a single row / single column (scalar)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no result – check parameters.")
    return row[0]

# -------------------------------------------------
# Exposed tools
# -------------------------------------------------

def fetch_periods_within_range(start_year: int, end_year: int) -> List[str]:
    """
    Return a list of period labels (strings) that fall between start_year and
    end_year, inclusive.  Only periods that are purely numeric (e.g. "2009")
    are returned – umbrella labels such as "2013 and thereafter" are ignored.
    The list is sorted in ascending order.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT period FROM lease_commitments
        WHERE period GLOB '[0-9][0-9][0-9][0-9]'  -- keep 4-digit years only
          AND CAST(period AS INTEGER) BETWEEN ? AND ?
        ORDER BY CAST(period AS INTEGER)
        """,
        (start_year, end_year),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_rent_obligation(period: str) -> float:
    """
    Return the rent obligation (as a float) for the given period (year).
    Raises ValueError if the period is not found or not numeric.
    """
    value = _query_single_value(
        "SELECT rent_obligations FROM lease_commitments WHERE period = ?", (period,)
    )
    return float(value)


def compute_range(values: List[float]) -> float:
    """
    Compute the mathematical range (max - min) of a list of numeric values.
    A ValueError is raised if the list is empty.
    """
    if not values:
        raise ValueError("Cannot compute range of an empty list")
    return max(values) - min(values)
