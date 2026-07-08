"""tools.py

Abstractions over the synthetic finance SQLite database.
Each function is a *tool* that an agent can call in order to
obtain specific pieces of information – no direct SQL access is
exposed.  Only the information required to answer the question
"What was the average cash flow from 2010 to 2012?" is surfaced.

All monetary figures are expressed in millions of U.S. dollars.
"""

import sqlite3
from typing import List, Dict

_DB_PATH = "synthetic_finance.db"  # default name created by the generator


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to execute a read-only SQL query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
    finally:
        conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_cash_flow_years() -> List[int]:
    """Return a list of fiscal years for which cash-flow data exists."""
    rows = _fetchall("SELECT year FROM CashFlow ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_cash_flow_for_year(year: int) -> float:
    """Return the reported cash-flow (in millions) for a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g. 2012).
    """
    rows = _fetchall("SELECT cash_flow_million FROM CashFlow WHERE year = ?;", (year,))
    if not rows:
        raise ValueError(f"No cash-flow data found for year {year}.")
    return rows[0][0]


def compute_average(values: List[float]) -> float:
    """Return the arithmetic mean of a list of numbers."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)
