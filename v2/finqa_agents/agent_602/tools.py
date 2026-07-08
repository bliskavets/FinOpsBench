import sqlite3
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _open_conn():
    """Internal helper to open a read-only SQLite connection."""
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tools that the agent will be able to call
# ---------------------------------------------------------------------------

def list_relevant_years() -> List[int]:
    """Return a list with the last four fiscal years that contain credit-risk data."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT year FROM derivative_credit_risk ORDER BY year DESC LIMIT 4;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_credit_risk_for_year(year: int) -> int:
    """Return the credit risk (carrying value) booked for the given year in millions.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2010).
    Returns
    -------
    int
        Carrying value expressed in millions.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT carrying_millions FROM derivative_credit_risk WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No credit-risk data available for year {year}.")
    return row[0]


def get_all_credit_risks_last_four_years() -> List[Tuple[int, int]]:
    """Return (year, carrying_millions) for the last four years available."""
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT year, carrying_millions FROM derivative_credit_risk ORDER BY year DESC LIMIT 4;"
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def convert_millions_to_billions(value_millions: int) -> float:
    """Convert a monetary figure expressed in millions to billions (with precision)."""
    return value_millions / 1000.0
