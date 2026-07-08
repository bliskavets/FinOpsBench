import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple = ()):
    """Helper function to execute a read-only query on the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools – the only interface an agent will see.
# ---------------------------------------------------------------------------

def list_debt_years_between(start_year: int, end_year: int) -> List[str]:
    """Return a list of year labels (as strings) that are numeric and fall
    between start_year and end_year inclusive.  Labels such as 'thereafter' or
    'total' are excluded.
    """
    query = "SELECT year_label FROM debt_maturities"
    rows = _query_db(query)
    years = []
    for (label,) in rows:
        if label.isdigit():
            y = int(label)
            if start_year <= y <= end_year:
                years.append(label)
    years.sort()  # ensure predictable order
    return years


def get_debt_maturity_for_year(year_label: str) -> int:
    """Given a numeric year label (e.g., '2019'), return the corresponding
    debt maturity amount in millions.
    """
    query = "SELECT amount_millions FROM debt_maturities WHERE year_label = ?"
    rows = _query_db(query, (year_label,))
    if not rows:
        raise ValueError(f"Year {year_label} not found in database")
    return rows[0][0]


def calculate_range(values: List[int]) -> int:
    """Compute the mathematical range (max - min) of a list of integers."""
    if not values:
        raise ValueError("Value list is empty")
    return max(values) - min(values)
