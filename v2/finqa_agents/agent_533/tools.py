import sqlite3
from pathlib import Path
from typing import List, Dict

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()):  # pragma: no cover
    """Internal helper to fetch all rows from the DB for a query."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOLS (these are the only callables the agent will see)
# ---------------------------------------------------------------------------

def list_years_with_allowance_type(allowance_type: str) -> List[int]:
    """Return a list of fiscal years for which a given allowance type exists.

    Parameters
    ----------
    allowance_type : str
        The allowance category, e.g. "borrowed" or "other".

    Returns
    -------
    List[int]
        A sorted list of year values (e.g. [2018, 2017, 2016]).
    """
    rows = _fetchall(
        """
        SELECT DISTINCT year
        FROM construction_allowances
        WHERE allowance_type = ?
        ORDER BY year DESC;
        """,
        (allowance_type,),
    )
    return [r[0] for r in rows]


def get_allowance_amount_for_year(year: int, allowance_type: str) -> int:
    """Fetch the allowance amount for a specific year & type.

    If no record is present, the function returns 0.

    Parameters
    ----------
    year : int
        The fiscal year of interest.
    allowance_type : str
        The allowance category of interest (e.g. "borrowed").

    Returns
    -------
    int
        The dollar amount (stored in the DB as an integer). If no data exists,
        0 is returned so that callers can safely sum across years.
    """
    rows = _fetchall(
        """
        SELECT amount
        FROM construction_allowances
        WHERE year = ? AND allowance_type = ?;
        """,
        (year, allowance_type),
    )
    if not rows:
        return 0
    # There should be at most one row per (year, type) by design.
    return rows[0][0]
