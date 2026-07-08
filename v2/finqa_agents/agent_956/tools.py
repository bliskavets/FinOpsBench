import sqlite3
from typing import List, Optional

# Path to the SQLite database created by ``synthetic_db_generator.py``.
# NOTE:  All tools will read-only connect to this file.  The agent does **not**
# have direct SQL access – it must rely on these helpers.
DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple = ()) -> Optional[int]:
    """Internal helper – execute a SELECT that returns a single row / column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


# ---------------------------------------------------------------------------
# Public tools (available to the agent)
# ---------------------------------------------------------------------------

def get_industrial_packaging_sales(year: int) -> Optional[int]:
    """Return industrial packaging *sales* (USD millions) for a given year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2007, 2008).

    Returns
    -------
    int or None
        Net sales in millions for the requested year or ``None`` if the year
        does not exist in the database.
    """
    query = """
        SELECT sales_in_millions
          FROM industrial_packaging_financials
         WHERE year = ?
    """
    return _fetch_one(query, (year,))


def list_financial_years() -> List[int]:
    """Return all years for which industrial packaging financial data exists."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM industrial_packaging_financials ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
