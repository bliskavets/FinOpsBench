import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # Default path; the harness will create / mount this file.

def _fetch_one(query: str, params: Union[tuple, list] = ()) -> float:
    """Helper to run a query that returns a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("No data returned for query")
    return float(row[0])

# ------------------------- Public Tools -------------------------

def list_all_periods() -> List[str]:
    """
    Return a list of all individual periods present in the lease_commitments table
    excluding the aggregated 'total' row. Agents can iterate over this list to
    retrieve period-specific figures using other tools.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT period FROM lease_commitments WHERE lower(period) != 'total'")
    periods = [r[0] for r in cur.fetchall()]
    conn.close()
    return periods


def get_rent_obligations_by_period(period: str) -> float:
    """
    Given a period (e.g., "2008", "2013 and thereafter"), return the rent
    obligations amount (in millions) for that period.
    """
    return _fetch_one(
        "SELECT rent_obligations FROM lease_commitments WHERE period = ?",
        (period,),
    )


def get_sublease_income_by_period(period: str) -> float:
    """
    Given a period, return the sublease rental income (in millions) for that
    period.  Note: values can be negative in the database to denote an offset
    against obligations.  Agents may need to take the absolute value when
    aggregating.
    """
    return _fetch_one(
        "SELECT sublease_rental_income FROM lease_commitments WHERE period = ?",
        (period,),
    )