import sqlite3
from typing import List, Dict

# NOTE: The SQLite file is always generated with the name ``synthetic_finance.db``
# by ``synthetic_db_generator.py``.  All helper-functions below open a *read-only*
# connection to that file, run a small query and immediately close the connection
# again so that the handle does not remain dangling.
DB_FILE = "synthetic_finance.db"

###############################################################################
# Low-level helpers (kept private – do **not** mention in the system prompt)
###############################################################################

def _fetch_one(query: str, params: tuple):
    """Run *query* expecting a **single** numeric result and return it as float."""
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for given parameters.")
        return float(row[0])
    finally:
        conn.close()

###############################################################################
# Public tools – these are the functions the agent will be allowed to call.
###############################################################################

def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of fiscal years for which ARO information exists."""
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(
            "SELECT DISTINCT fiscal_year FROM asset_retirement_obligations ORDER BY fiscal_year;"
        )
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_aro_reference_points(year: int) -> List[str]:
    """Return all reference points recorded for *year* (e.g. 'start_of_year')."""
    conn = sqlite3.connect(DB_FILE)
    try:
        cur = conn.execute(
            "SELECT DISTINCT reference_point FROM asset_retirement_obligations WHERE fiscal_year = ?;",
            (year,),
        )
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_aro_amount(year: int, reference_point: str) -> float:
    """Return the Asset-Retirement-Obligation amount (in millions of USD).

    Parameters
    ----------
    year : int
        Fiscal year for which the value is requested.
    reference_point : str
        Either 'start_of_year' or 'end_of_year'.  Case insensitive.
    """
    reference_point = reference_point.lower().strip()
    amount = _fetch_one(
        """
        SELECT amount_million
        FROM   asset_retirement_obligations
        WHERE  fiscal_year = ? AND lower(reference_point) = ?
        """,
        (year, reference_point),
    )
    return amount


def compute_percentage_change(start_value: float, end_value: float) -> float:
    """Return the percentage change from *start_value* to *end_value*.

    The formula applied is: ``(end ‑ start) / start * 100``.  A **negative**
    result therefore indicates a decrease.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute a percentage change.")
    return (end_value - start_value) / start_value * 100.0
