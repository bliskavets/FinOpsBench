import sqlite3
from pathlib import Path
from typing import List, Union

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal-use) – open DB connection read-only
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic finance DB."""
    # URI mode so we can enforce read-only regardless of OS-level perms
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools – these will be exposed to the agent
# ---------------------------------------------------------------------------

def get_available_cash_years() -> List[int]:
    """Return a sorted list of fiscal years for which we store cash balances."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM cash_and_cash_equivalents ORDER BY year;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_cash_ending_balance(year: Union[int, str]) -> float:
    """Return the year-end cash & cash equivalents balance (in billions) for *year*.

    Parameters
    ----------
    year : int or str
        The fiscal year (e.g., 2013).  The function is lenient and allows a
        string that can be cast to an integer.

    Returns
    -------
    float
        Ending cash & cash equivalents balance expressed in billions of
        dollars (two-decimal precision as stored in the DB).
    """
    yr = int(year)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT ending_balance_bln FROM cash_and_cash_equivalents WHERE year = ?;",
            (yr,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No cash balance data for fiscal year {yr}.")
    return float(row[0])
