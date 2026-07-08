import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to execute a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ------------------------- Public tools for the agent -------------------------

def get_goodwill_amount(reporting_unit: str, year: int) -> float:
    """Return the goodwill amount (in millions) for the given reporting unit and year.

    Parameters
    ----------
    reporting_unit : str
        The name of the reporting unit (e.g., "Market Making", "Retail Brokerage").
    year : int
        The calendar year of interest.

    Returns
    -------
    float
        Goodwill amount in millions of dollars. If no record is found, returns 0.0.
    """
    rows = _query_db(
        """
        SELECT amount_millions
        FROM goodwill_allocations
        WHERE LOWER(reporting_unit) = LOWER(?) AND year = ?
        """,
        (reporting_unit, year),
    )
    return rows[0][0] if rows else 0.0


def get_total_goodwill(year: int) -> float:
    """Return the total goodwill (in millions) across all reporting units for a given year."""
    rows = _query_db(
        """
        SELECT amount_millions
        FROM goodwill_allocations
        WHERE LOWER(reporting_unit) = 'total goodwill' AND year = ?
        """,
        (year,),
    )
    return rows[0][0] if rows else 0.0


def calculate_percentage(part: float, whole: float, decimal_places: int = 0) -> str:
    """Calculate the percentage of `part` out of `whole` and format it as a string.

    The result is rounded to the specified number of decimal places and a percent sign
    is appended (e.g., "7%" or "7.36%").
    """
    if whole == 0:
        return "0%"
    percentage = (part / whole) * 100
    formatted = f"{round(percentage, decimal_places)}%" if decimal_places else f"{round(percentage)}%"
    return formatted
