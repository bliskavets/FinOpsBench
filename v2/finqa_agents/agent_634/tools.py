import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: Union[tuple, list] = ()):  # internal helper, **not** exposed as a tool
    """Low-level helper to read from the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# -----------------------------------------------------------------------------
# Tools that an agent can call
# -----------------------------------------------------------------------------

def list_years_with_rent_expense() -> List[int]:
    """Return a list of fiscal years for which rent-expense data is available."""
    rows = _query_db("SELECT year FROM rent_expense ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_rent_expense_for_year(year: int) -> float:
    """Return the total rent expense (in millions) for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year to look up, e.g. 2011.
    Returns
    -------
    float
        Rent expense in millions. Raises ValueError if the year does not exist.
    """
    rows = _query_db(
        "SELECT amount_million FROM rent_expense WHERE year = ?;", (year,)
    )
    if not rows:
        raise ValueError(f"No rent-expense data found for year {year}.")
    return float(rows[0][0])


__all__ = [
    "list_years_with_rent_expense",
    "get_rent_expense_for_year",
]