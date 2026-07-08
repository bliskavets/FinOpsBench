import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default path where the synthetic DB is generated


def _get_connection():
    """Internal helper to get a SQLite connection to the finance DB."""
    return sqlite3.connect(DB_PATH)


# ======================================================================
#                      Tools exposed to the agent
# ======================================================================

def list_years_with_pension_data() -> List[int]:
    """Return a sorted list of years for which the database contains net pension cost data."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT year FROM pension_costs ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_net_pension_cost(year: int) -> float:
    """Return the net pension cost (in millions of dollars) for the specified year.

    If the year is not found in the database, a ValueError is raised.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT net_pension_cost FROM pension_costs WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No pension data found for year {year}.")
    return float(row[0])


def calculate_average(values: List[float]) -> float:
    """Compute the arithmetic mean of a list of numbers (helper tool)."""
    if not values:
        raise ValueError("Cannot compute average of an empty list")
    return sum(values) / len(values)
