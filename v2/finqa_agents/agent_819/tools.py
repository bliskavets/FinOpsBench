import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default path where the synthetic DB generator stores the database

# ---------------------------------------------------------------------------
#                           INTERNAL DB HELPER
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Union[tuple, list] = ()):  # noqa: D401
    """Execute a read-only SQL query against the synthetic database and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
#                                 TOOLS
# ---------------------------------------------------------------------------

def get_all_years_with_interest_income() -> List[int]:
    """Return a list of all years for which interest-income data are stored in the DB."""
    rows = _run_query("SELECT year FROM interest_income ORDER BY year ASC")
    return [row[0] for row in rows]


def get_interest_income_for_year(year: int) -> float:
    """Return the interest-income amount (in millions) for the specified *year*.

    Raises
    ------
    ValueError
        If the requested year is not present in the database.
    """
    rows = _run_query("SELECT amount FROM interest_income WHERE year = ?", (year,))
    if not rows:
        raise ValueError(f"No interest-income entry found for year {year}.")
    return float(rows[0][0])


def sum_numbers(numbers: List[float]) -> float:
    """Return the arithmetic sum of a list of numeric values."""
    return float(sum(numbers))
