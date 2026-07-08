import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default path; can be overridden by passing a different path to helpers


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to create a read-only connection to the SQLite DB."""
    path = db_path or DB_PATH
    # SQLite does not support native read-only flags easily across platforms, but we will
    # simply open a regular connection – the generator created the DB already.
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_commitment_amount(year_bucket: str, db_path: Optional[str] = None) -> float:
    """Return the dollar amount (in millions) of purchase commitments for the given year bucket.

    Parameters
    ----------
    year_bucket : str
        One of the keys like "2016", "2017", "2018", "2019", "2020", or "thereafter".
    db_path : str, optional
        Path to the SQLite database (defaults to synthetic_finance.db).

    Returns
    -------
    float
        Amount in millions of dollars for the requested bucket.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_millions FROM purchase_commitments WHERE year_bucket = ?;",
        (year_bucket,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year bucket '{year_bucket}' not found in database.")
    return float(row[0])


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_total_purchase_commitments(db_path: Optional[str] = None) -> float:
    """Return the company-wide total of enforceable purchase commitments (in millions).

    This value corresponds to the grand total shown in the commitments disclosure table.
    """
    conn = _get_connection(db_path)
    cur = conn.cursor()
    cur.execute("SELECT total_millions FROM commitments_total WHERE id = 1;")
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total commitments not found in database.")
    return float(row[0])
