import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default path where the generator writes the DB


def _get_connection(db_path: str = DB_PATH):
    """Helper: return a sqlite3 connection to the synthetic finance DB."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Data-access tools (these are abstractions – no raw SQL access for the agent)
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """
    Return a list of every fiscal year for which option-pricing assumptions are
    stored in the database. The list is sorted in ascending order.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM assumptions ORDER BY year ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_risk_free_rate(year: int) -> Union[float, None]:
    """
    Retrieve the risk-free rate of return (in percent, e.g. 2.5 for 2.5%) that
    was used for option valuation in the specified fiscal year.

    If the year does not exist in the database, the function returns None.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT risk_free_rate FROM assumptions WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Numerical helper tool (kept separate so the agent must chain calls)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Calculate the percent decrease/increase from *old_value* to *new_value*.

    The result is positive when the value decreases (e.g. 3.2 -> 2.5 yields
    21.9), negative when it increases. The return value is rounded to one
    decimal place.
    """
    if old_value == 0:
        raise ValueError("Old value cannot be zero for percentage change calculation.")
    change = old_value - new_value  # positive if decline, negative if increase
    percent_change = (change / old_value) * 100
    return round(percent_change, 1)

__all__ = [
    "get_available_years",
    "get_risk_free_rate",
    "calculate_percentage_change",
]