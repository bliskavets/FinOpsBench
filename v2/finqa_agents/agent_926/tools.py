import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # All tools assume the DB is already generated at this path.


def _open_conn(db_path: str = DB_PATH):
    """Utility helper – opens a read-only connection to the SQLite database."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Acquisition-level helpers
# ---------------------------------------------------------------------------

def list_all_acquisitions() -> List[str]:
    """
    Return a list with the *names* of every acquisition that exists in the
    synthetic database.  This is a discovery helper so an agent can learn which
    acquisitions are stored before drilling down for details.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute("SELECT name FROM acquisitions ORDER BY name;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_total_purchase_price(acquisition_name: str) -> Optional[float]:
    """
    Given the *name* of an acquisition, return the total purchase price (in
    millions of USD) that was paid for that target.  Returns `None` if the
    acquisition is not found.
    """
    conn = _open_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT total_purchase_price
        FROM acquisitions
        WHERE name = ?;
        """,
        (acquisition_name,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Purchase price allocation helpers
# ---------------------------------------------------------------------------

def get_allocation_amount(acquisition_name: str, allocation_item: str) -> Optional[float]:
    """
    For a specific acquisition, return the dollar amount (in millions) that was
    allocated to a particular purchase-price allocation *item*.  For example,
    passing allocation_item="vessels under construction" would return 694.0 for
    the Eastern Echo deal.  Returns `None` if either the acquisition or the
    item is not found.
    """
    conn = _open_conn()
    cur = conn.cursor()

    # Resolve acquisition id first
    cur.execute("SELECT id FROM acquisitions WHERE name = ?;", (acquisition_name,))
    acq_row = cur.fetchone()
    if acq_row is None:
        conn.close()
        return None
    acq_id = acq_row[0]

    # Now fetch the allocation amount
    cur.execute(
        """
        SELECT amount
        FROM purchase_price_allocation
        WHERE acq_id = ? AND LOWER(item) = LOWER(?);
        """,
        (acq_id, allocation_item),
    )
    alloc_row = cur.fetchone()
    conn.close()
    return None if alloc_row is None else float(alloc_row[0])


# ---------------------------------------------------------------------------
# Convenience math helper (kept separate so an agent might combine steps)
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """
    Generic percentage helper that returns a formatted string like "82.8%" with
    a configurable number of decimal places.
    """
    if whole == 0:
        raise ValueError("Cannot divide by zero when computing percentage.")
    pct = (part / whole) * 100
    return f"{pct:.{decimals}f}%"