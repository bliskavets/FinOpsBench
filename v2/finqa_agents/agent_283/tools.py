import sqlite3
from typing import List, Dict, Any

DB_PATH = "synthetic_finance.db"  # Default path; the DB generator stores the file here


def _connect():
    """Internal helper to obtain a read-only connection to the SQLite DB."""
    # sqlite3 in Python does not offer strict read-only, but we open a normal
    # connection and guarantee that the public API does not perform writes.
    return sqlite3.connect(DB_PATH)


# ---------------------------------------------------------------------------
# Public tools that the agent will be allowed to call
# ---------------------------------------------------------------------------

def list_acquisitions_by_acquirer(acquirer: str) -> List[Dict[str, Any]]:
    """Return a list with basic information on all acquisitions performed by
    the given acquirer.

    Each element is a dict containing:
        id                – Internal acquisition identifier (int)
        target            – Name of the target company (str)
        acquisition_date  – Date the deal closed, ISO-8601 string (YYYY-MM-DD)

    The agent can use the `id` field to request more granular data via other
    tools.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id, target, acquisition_date
        FROM acquisitions
        WHERE LOWER(acquirer) = LOWER(?)
        ORDER BY acquisition_date
        """,
        (acquirer,),
    )
    rows = cur.fetchall()
    conn.close()

    result = [
        {"id": row[0], "target": row[1], "acquisition_date": row[2]} for row in rows
    ]
    return result


def get_acquisition_consideration(acquisition_id: int) -> Dict[str, Any]:
    """Given an acquisition `id`, return the component of consideration that
    involves equity issuance.

    Output is a dict with two keys:
        shares_issued      – Number of shares issued (int)
        share_value_total  – Aggregate market value assigned to those shares
                              in thousands of dollars (float)
    If the `id` does not exist or no shares were issued, the dict is empty.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT shares_issued, share_value_total
        FROM acquisitions
        WHERE id = ?
        """,
        (acquisition_id,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return {}
    shares, total_val = row
    if shares is None or total_val is None:
        return {}
    return {"shares_issued": shares, "share_value_total": total_val}


def calculate_price_per_share(total_value: float, shares: int, precision: int = 1) -> float:
    """Utility tool that computes the per-share price.

    The result is rounded to the number of decimal places specified by
    `precision` (defaults to one).
    """
    if shares == 0:
        raise ValueError("Cannot divide by zero – shares_issued is 0.")
    price = total_value / shares
    return round(price, precision)
