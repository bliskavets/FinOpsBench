import sqlite3
from typing import List, Tuple

DATABASE_PATH = "synthetic_finance.db"


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility function to execute a read-only query against the synthetic finance DB."""
    conn = sqlite3.connect(DATABASE_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_available_companies() -> List[str]:
    """Return a list with all distinct company names stored in the database."""
    rows = _query_db("SELECT DISTINCT company FROM cumulative_returns")
    return [r[0] for r in rows]


def get_cumulative_value(company: str, year: int) -> float:
    """Return the cumulative total return *value* (in $) for a given company and year.

    Example: get_cumulative_value("Edwards Lifesciences", 2016) -> 265.06
    """
    rows = _query_db(
        """
        SELECT cumulative_value FROM cumulative_returns
        WHERE company = ? AND year = ?
        """,
        (company, year),
    )
    if not rows:
        raise ValueError(f"No cumulative return value found for {company!r} in {year}.")
    # the schema ensures a single row
    return rows[0][0]


def get_initial_investment() -> float:
    """Return the default initial investment amount used in the scenario (always $100)."""
    return 100.0


def calculate_percentage_return(initial_amount: float, final_amount: float) -> float:
    """Calculate the cumulative percentage return given an initial and a final value.

    The function returns the *percentage* value, e.g. 165.0 for a 165 % return.
    The result is rounded to the nearest whole number (standard financial practice).
    """
    if initial_amount == 0:
        raise ZeroDivisionError("Initial amount cannot be zero when calculating returns.")
    pct = round(((final_amount - initial_amount) / initial_amount) * 100)
    return pct