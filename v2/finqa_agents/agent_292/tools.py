import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path("synthetic_finance.db")  # default location created by synthetic_db_generator.py


def _get_connection():
    """Helper that returns a sqlite3 connection to the synthetic finance DB."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' was not found. Run synthetic_db_generator.py first."
        )
    return sqlite3.connect(DB_PATH)


# =====================
#   Public  TOOLS
# =====================

def fetch_purchase_commitment(bucket: str) -> float:
    """
    Retrieve the dollar amount (in millions) of enforceable purchase commitments
    that fall into the specified *bucket*.

    A bucket can be a calendar year (e.g. "2016", "2017"), the literal string
    "thereafter" for obligations beyond the last discrete year disclosed, or
    "total" for the grand total of all buckets.

    Parameters
    ----------
    bucket : str
        The bucket identifier as stored in the commitments schedule.

    Returns
    -------
    float
        Dollar amount of commitments (in millions) for the requested bucket.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM purchase_commitments WHERE bucket = ? COLLATE NOCASE",
        (bucket,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown bucket '{bucket}'.")
    return float(row[0])


def list_available_commitment_buckets() -> List[Tuple[str, float]]:
    """
    Return a list of all purchase commitment buckets along with their amounts.
    This can be used for exploratory purposes or sanity-checking intermediate
    calculations.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT bucket, amount FROM purchase_commitments")
    rows = cur.fetchall()
    conn.close()
    return [(str(bucket), float(amount)) for bucket, amount in rows]