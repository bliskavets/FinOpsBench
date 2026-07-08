import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

######################################################################
# Helper (non-exported)                                               #
######################################################################

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Utility to run a SELECT that returns a single numeric column."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

######################################################################
# Exported tools                                                     #
######################################################################

def get_interest_payment(year: int) -> float:
    """
    Retrieve the amount of cash interest payments (in millions of USD) made
    by the company for a given fiscal *year*.

    Parameters
    ----------
    year : int
        The fiscal year whose interest-payment total you want.

    Returns
    -------
    float
        The interest paid in that year, expressed in millions of dollars.
        If no record exists for the supplied year, the function returns None.
    """
    return _fetch_one(
        "SELECT amount_million FROM interest_payments WHERE year = ?;", (year,)
    )


def list_interest_payment_years() -> List[int]:
    """
    List all fiscal years for which interest-payment information is available
    in the synthetic database.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        rows = conn.execute("SELECT year FROM interest_payments ORDER BY year;").fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()
