import os
import sqlite3
from typing import Optional

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


def _get_conn(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only connection to the synthetic database."""
    path = db_path or _DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Database file '{path}' was not found. Have you run synthetic_db_generator.py?"
        )
    # No WAL / journaling tweaks are necessary for the small synthetic DB
    return sqlite3.connect(path)


# -------------------- Public tools --------------------

def get_technical_solutions_operating_income(year: int) -> float:
    """Return operating income (in millions of USD) for the Technical Solutions segment for a given fiscal year.

    Arguments
    ---------
    year : int
        The fiscal year of interest, e.g., 2017 or 2018.

    Returns
    -------
    float
        Operating income in millions of USD.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT income_millions
        FROM operating_income
        WHERE segment = ? AND fiscal_year = ?
        """,
        ("Technical Solutions", year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No operating income data found for Technical Solutions in fiscal year {year}."
        )
    return float(row[0])


def calculate_growth_rate(previous_value: float, current_value: float, precision: int = 1) -> str:
    """Calculate percentage growth from previous_value to current_value.

    The result is returned as a string with a trailing percent sign, rounded to the given
    number of decimal places (default 1).
    """
    if previous_value == 0:
        raise ValueError("Cannot calculate growth rate when previous value is zero.")
    growth = (current_value - previous_value) / previous_value * 100.0
    format_str = "{0:.%df}%%" % precision
    return format_str.format(round(growth, precision))


def list_available_years_for_segment(segment: str = "Technical Solutions") -> list:
    """Return a sorted list of fiscal years available for the given segment in the database."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT fiscal_year FROM operating_income WHERE segment = ? ORDER BY fiscal_year
        """,
        (segment,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years