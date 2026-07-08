import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # Default path used by synthetic_db_generator.py


def _run_query(query: str, params: tuple = ()):  # Internal helper, not exposed as a tool
    """Execute a read-only query against the sqlite database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_years_with_pretax_pension_expense() -> List[int]:
    """
    Return a list of years for which we have recorded pretax pension expense
    information in the finance database.
    """
    rows = _run_query("SELECT year FROM pretax_pension_expense ORDER BY year;")
    return [row[0] for row in rows]


def get_pretax_pension_expense(year: int) -> int:
    """
    Given a calendar year (e.g., 2009), return the pretax pension expense
    expressed in millions for that year. Raises ValueError if the year is not
    found in the database.
    """
    rows = _run_query(
        "SELECT amount_million FROM pretax_pension_expense WHERE year = ?;", (year,)
    )
    if not rows:
        raise ValueError(f"No pretax pension expense found for year {year}.")
    return rows[0][0]
