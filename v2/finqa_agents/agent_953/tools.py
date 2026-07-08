import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default path where the DB generator stores the file

# ---------------------------------------------------------------------------
# Helper (internal) – not exposed as a tool directly
# ---------------------------------------------------------------------------

def _connect():
    """Return a connection to the SQLite database defined by DB_PATH."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tools – every function below is intended to be callable by the agent
# ---------------------------------------------------------------------------

def list_available_acquisitions() -> List[str]:
    """Return a list with the names of all acquisitions stored in the database."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT acq_name FROM acquisitions ORDER BY acq_id;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_total_assets_for_acquisition(acquisition_name: str) -> Optional[float]:
    """Return the total assets acquired for a given acquisition name.

    If the acquisition does not exist, None is returned."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total_assets FROM acquisitions WHERE acq_name = ?;",
            (acquisition_name,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_amount_allocated_to_category(acquisition_name: str, category: str) -> Optional[float]:
    """Return the amount that was allocated to a category within a specific acquisition.

    The search is case-insensitive on the category field.  If nothing is found,
    None is returned."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT aa.amount
            FROM asset_allocations aa
            JOIN acquisitions a ON a.acq_id = aa.acq_id
            WHERE a.acq_name = ? AND lower(aa.category) = lower(?)
            ;
            """,
            (acquisition_name, category),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


__all__ = [
    "list_available_acquisitions",
    "get_total_assets_for_acquisition",
    "get_amount_allocated_to_category",
]