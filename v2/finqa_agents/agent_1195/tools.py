import os
import sqlite3
from typing import List

"""
Tools for interacting with the synthetic_finance.db database.

Every tool is an isolated helper focused on ONE atomic piece of information so
that an agent needs to chain several of them together to get the full answer.
The database file is expected at the path given by the environment variable
`FINANCE_DB_PATH`; if the variable is not set we fall-back to
"synthetic_finance.db" in the current working directory.
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _connect():
    """Return a read-only SQLite connection."""
    # URI mode with query parameter mode=ro makes the DB read-only which is the
    # safest for a tool the agent can call repeatedly.
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Expected SQLite database at '{_DB_PATH}' – did you run the database generator?"
        )
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# Tool 1: discover which fiscal years have standby-LOC security data
# ---------------------------------------------------------------------------

def list_years_with_loc_security() -> List[int]:
    """Return a list of fiscal years for which we have secured-percentage data
    regarding standby letters of credit.

    Example: [2008, 2007]
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM letters_of_credit_security ORDER BY year DESC;")
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2: fetch the secured-percentage for a specific year
# ---------------------------------------------------------------------------

def get_loc_security_percentage(year: int) -> int:
    """Given a fiscal year, return the percentage of standby letters of credit
    that were secured in that year.

    Parameters
    ----------
    year : int
        The year of interest, e.g. 2008 or 2007.
    Returns
    -------
    int
        The secured-percentage value (e.g. 66 for 66 %).  Raises `ValueError` if
        the year is not present in the database.
    """
    conn = _connect()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT secured_percentage FROM letters_of_credit_security WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No secured-percentage data for year {year}")
        return row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 3: compute a simple arithmetic average of a list of numbers
# ---------------------------------------------------------------------------

def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of the supplied numeric values.

    This is intentionally provided as a separate tool so that agents can decide
    whether to off-load the arithmetic or do it internally.
    """
    if not numbers:
        raise ValueError("Input list must contain at least one value to compute an average.")
    return sum(numbers) / len(numbers)
