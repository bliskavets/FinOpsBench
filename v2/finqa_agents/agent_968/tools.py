import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # Default location for the generated database


def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Helper that executes a query expected to return a single integer cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Main exposed tools
# ---------------------------------------------------------------------------

def get_cash_amount_for_year(year: int) -> int:
    """
    Return the amount of cash and cash equivalents (in millions of dollars)
    that the company held for the specified *year*.

    Parameters
    ----------
    year : int
        The fiscal year for which the cash balance is requested (e.g., 2017).

    Returns
    -------
    int
        Cash and cash equivalents in millions of dollars.
    """
    value = _fetch_single_value(
        "SELECT cash_and_cash_equivalents FROM liquidity_resources WHERE year = ?;",
        (year,),
    )
    if value is None:
        raise ValueError(f"No cash information found for year {year}.")
    return value


def list_available_years() -> List[int]:
    """
    Return a list of fiscal years for which cash and cash-equivalent data exist
    in the liquidity_resources table.  Useful for exploration.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT year FROM liquidity_resources ORDER BY year;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()