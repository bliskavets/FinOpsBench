import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location that synthetic_db_generator.py writes to

# -------------------------  INTERNAL DB ACCESSOR -------------------------

def _fetch_single_value(company: str, date: str) -> float:
    """Internal helper that fetches a single cumulative total value for a company on a given date.
    Raises ValueError if no record found. This helper is not meant to be used directly by the agent.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT cumulative_total FROM cumulative_returns
            WHERE company = ? AND as_of = ?
            """,
            (company, date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for {company} on {date}")
        return float(row[0])
    finally:
        conn.close()

# -------------------------  PUBLIC TOOLS -------------------------

def get_company_value_on_date(company: str, date: str) -> float:
    """Return the cumulative total shareholder return value for a given company measured on `date`.

    Parameters
    ----------
    company : str
        The name of the company or market index (e.g., "Apple Inc."). The comparison is case–insensitive.
    date : str
        A date string in ISO format (YYYY-MM-DD) that corresponds to the fiscal year-end measurement date.

    Returns
    -------
    float
        The cumulative total return figure (e.g., 100.0, 437.0).
    """
    return _fetch_single_value(company, date)


def list_available_measurement_dates(company: str) -> List[str]:
    """Return an ordered list of all measurement dates stored for a specific company / index."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT as_of FROM cumulative_returns
            WHERE company = ? ORDER BY as_of
            """,
            (company,),
        )
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def calculate_absolute_difference(first_value: float, second_value: float) -> float:
    """Compute the simple arithmetic difference second_value - first_value.

    This tool is deliberately generic so that an agent needs to obtain the two
    appropriate values first and then combine them in a second step.
    """
    return second_value - first_value
