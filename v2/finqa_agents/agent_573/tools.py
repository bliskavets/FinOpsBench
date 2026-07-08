import sqlite3
import os
from typing import Optional

# Default path to the database that synthetic_db_generator.py creates.
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_single_value(query: str, params: tuple) -> Optional[float]:
    """Helper to execute a SQL query that is expected to return a single row / column.

    Returns None if nothing is found.
    """
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure to run the synthetic_db_generator first."
        )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------- TOOLS ---------------------------- #

def fetch_total_net_interest_income_managed(year: int) -> float:
    """Return JPMorgan Chase & Co. total net interest income (managed basis) for a given year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2016).

    Returns
    -------
    float
        Total net interest income (managed basis) in millions of USD.
    """
    query = "SELECT total_managed FROM net_interest_income WHERE year = ?;"
    result = _query_single_value(query, (year,))
    if result is None:
        raise ValueError(f"No total net interest income data found for year {year}.")
    return result


def fetch_cib_markets_net_interest_income(year: int) -> float:
    """Return CIB Markets net interest income for a given year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2016).

    Returns
    -------
    float
        CIB Markets net interest income in millions of USD.
    """
    query = "SELECT cib_markets FROM net_interest_income WHERE year = ?;"
    result = _query_single_value(query, (year,))
    if result is None:
        raise ValueError(f"No CIB Markets net interest income data found for year {year}.")
    return result


# A small helper tool that can be useful but is not strictly necessary for the answer.
# It adds one extra hop possibility.

def list_available_years() -> list:
    """Return all fiscal years for which net interest income data is available."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure to run the synthetic_db_generator first."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM net_interest_income ORDER BY year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
