import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Utility helpers (internal)
# ---------------------------------------------------------------------------

def _open_conn(path: str = DB_PATH):
    """Open a read-only connection to the SQLite DB."""
    return sqlite3.connect(path, check_same_thread=False)

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_acquisitions(month: int, year: int) -> List[Dict]:
    """
    Return a list of acquisitions that *closed* during the specified month & year.

    Parameters
    ----------
    month : int
        Calendar month (1-12).
    year : int
        Four-digit calendar year (e.g. 2010).

    Returns
    -------
    acquisitions : List[Dict]
        Each element has keys:  id (int), target (str), announce_date (str).
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, target, announce_date
            FROM acquisitions
            WHERE strftime('%m', announce_date) = :mm
              AND strftime('%Y', announce_date) = :yy
            ORDER BY announce_date;
            """,
            {"mm": f"{month:02d}", "yy": str(year)},
        )
        rows = cur.fetchall()
        return [
            {"id": r[0], "target": r[1], "announce_date": r[2]} for r in rows
        ]
    finally:
        conn.close()


def get_acquisition_financials(acquisition_id: int) -> Dict:
    """
    Fetch the key financial terms for a single acquisition.

    Returns a dict with keys:
        percent_acquired – float (e.g. 65.0)
        cash_consideration_musd – float (e.g. 86.9)
    """
    conn = _open_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT percent_acquired, cash_consideration_musd
            FROM acquisitions
            WHERE id = ?;
            """,
            (acquisition_id,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No acquisition with id={acquisition_id} found.")
        return {"percent_acquired": row[0], "cash_consideration_musd": row[1]}
    finally:
        conn.close()


def compute_implied_total_value(cash_consideration_musd: float, percent_acquired: float) -> float:
    """Compute the implied 100% enterprise value of the acquisition (in $ million)."""
    if percent_acquired == 0:
        raise ZeroDivisionError("percent_acquired must be non-zero")
    return cash_consideration_musd / (percent_acquired / 100.0)


# For easy discovery by agent frameworks that auto-register tools, we expose a list
# of callables.  (Not required but often convenient.)
__all__ = [
    "list_acquisitions",
    "get_acquisition_financials",
    "compute_implied_total_value",
]