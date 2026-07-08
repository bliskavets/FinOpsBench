import sqlite3
from typing import List, Dict, Any

# -----------------------------------------------------------------------------
# tools.py
# -----------------------------------------------------------------------------
# A minimal set of high-level helper functions ("tools") that an autonomous
# agent can call to gather information from the synthetic SQLite database.  The
# agent is not given direct SQL access—only these safe abstractions.
# -----------------------------------------------------------------------------

# NOTE:  All tools assume the database file is located in the same directory
# as this script and is named ``synthetic_finance.db`` (the default produced by
# the synthetic_db_generator.py script).  If you change the location or name of
# the database, adjust the DATABASE_PATH constant below accordingly.

DATABASE_PATH = "synthetic_finance.db"

def _execute_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to run a read-only query and fetch all rows."""
    conn = sqlite3.connect(DATABASE_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# -------------------------------------------------------------------------
# Public tools (the agent sees these docstrings as part of the function’s
# __name__ and __doc__).  Keep explanations concise but clear.
# -------------------------------------------------------------------------

def list_rental_categories() -> List[str]:
    """Return a list of distinct rental expense categories that exist in the database."""
    rows = _execute_query("SELECT DISTINCT category FROM rental_expenses ORDER BY category ASC;")
    return [r[0] for r in rows]

def list_years() -> List[int]:
    """Return a sorted list of years for which rental expense data is available."""
    rows = _execute_query("SELECT DISTINCT year FROM rental_expenses ORDER BY year DESC;")
    return [int(r[0]) for r in rows]

def get_rental_amount(category: str, year: int) -> float:
    """Given a rental expense category (e.g., 'contingent rental') and a year,
    return the recorded amount (in millions).  Raises ValueError if not found."""
    rows = _execute_query(
        "SELECT amount FROM rental_expenses WHERE category = ? AND year = ?;",
        (category, year),
    )
    if not rows:
        raise ValueError(f"No entry found for category '{category}' in year {year}.")
    return float(rows[0][0])
