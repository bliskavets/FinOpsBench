import os
import sqlite3
from typing import Optional

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"The database file '{DB_PATH}' does not exist. Make sure the synthetic "
            "database has been generated before using the tools."
        )
    return sqlite3.connect(DB_PATH)


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility wrapper to fetch single row/single column results."""
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_commitment_amount_for_year(year: str) -> float:
    """
    Retrieve the contractual commitment amount (in millions) for a specific year.

    Parameters
    ----------
    year : str
        The fiscal year to query. Acceptable inputs are the literal strings
        "2015", "2016", "2017", "2018", "2019", or "thereafter".

    Returns
    -------
    float
        Dollar amount (in millions) committed for the given year.
    """
    value = _fetch_single_value(
        "SELECT amount_millions FROM commitments_summary WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"Year '{year}' not found in commitments_summary table.")
    return float(value)


def get_total_contractual_commitments() -> float:
    """
    Retrieve the grand total of all contractual commitments (in millions) across
    every year bucket.

    Returns
    -------
    float
        Total contractual commitments (in millions) for all periods combined.
    """
    value = _fetch_single_value(
        "SELECT amount_millions FROM commitments_summary WHERE year = 'total';", ()
    )
    if value is None:
        raise RuntimeError("Total commitments value not found in the database.")
    return float(value)
