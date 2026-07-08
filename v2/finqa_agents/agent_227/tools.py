import sqlite3
import os
from typing import Optional

# -----------------------------------------------------------------------------
# tools.py – A minimal set of abstractions over the synthetic_finance.db
# -----------------------------------------------------------------------------
# The tools defined here are the ONLY interface an agent will have to retrieve
# information from the underlying SQLite database and to carry out basic
# calculations needed to answer questions about cumulative returns.
# -----------------------------------------------------------------------------

DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection."""
    # We open the DB in read-only mode to protect the data from accidental writes.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Finance-data access tools
# -----------------------------------------------------------------------------

def get_company_value_on_date(company: str, date_iso: str) -> Optional[float]:
    """Return the $100-basis cumulative value for a company on a given date.

    Parameters
    ----------
    company : str
        Company or index name exactly as stored in the database.
    date_iso : str
        Date in ISO format YYYY-MM-DD (e.g. "2011-09-30").

    Returns
    -------
    float | None
        The cumulative value if present, otherwise None.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM cumulative_values
            WHERE company = ? AND date = ?
            LIMIT 1;
            """,
            (company, date_iso),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


def list_available_companies() -> list:
    """Return a list of all distinct company/index names present in the DB."""
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT company FROM cumulative_values ORDER BY company;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Calculation helpers
# -----------------------------------------------------------------------------

def calculate_percentage_return(start_value: float, end_value: float) -> float:
    """Compute percentage return given a starting and ending cumulative value.

    The return is calculated as (end_value - start_value) / start_value * 100.
    The result is rounded to the nearest whole percentage point because the
    source disclosure rounds to whole percents.
    """
    if start_value == 0:
        raise ValueError("Start value cannot be zero when calculating return.")
    return round((end_value - start_value) / start_value * 100)
