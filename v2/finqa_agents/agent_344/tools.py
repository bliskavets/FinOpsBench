import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _query_db(query: str, params: tuple = ()):  # internal helper (not exposed as a tool)
    """Run a read-only query against the synthetic finance database and return the first column
    of the first row (or None).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_vesting_shares(year_bucket: str, db_path: Optional[str] = None) -> int:
    """Return the number of restricted shares scheduled to vest for the given `year_bucket`.

    Example year_bucket values: "2017", "2020", "thereafter" (represents vesting after 2021).
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        "SELECT shares FROM restricted_stock_vesting WHERE year_bucket = ?", (year_bucket,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Year bucket '{year_bucket}' not found in restricted_stock_vesting table.")
    return int(row[0])


def get_total_outstanding_restricted_shares(db_path: Optional[str] = None) -> int:
    """Return the total outstanding number of restricted shares, across all vesting years."""
    path = db_path or DB_PATH
    return get_vesting_shares("total outstanding", db_path=path)