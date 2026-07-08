import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: str = DB_PATH):
    """Utility helper to get a read-only connection to the SQLite DB."""
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def list_year_buckets_for_commitment(commitment_type: str, *, db_path: str = DB_PATH) -> List[str]:
    """
    Return all distinct year buckets that exist for a given commitment type.

    Example year buckets: "2015", "2016", "2017", "2018", "2019", "thereafter", "total".
    This tool helps a user discover which temporal buckets are stored for a particular
    commitment_type without revealing the numeric amounts yet.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT DISTINCT year_bucket
                   FROM commitments
                  WHERE commitment_type = ?
               ORDER BY year_bucket""",
            (commitment_type.lower(),),
        )
        rows = [r[0] for r in cur.fetchall()]
    return rows


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def get_amount_for_commitment_year(commitment_type: str, year_bucket: str, *, db_path: str = DB_PATH) -> Optional[float]:
    """
    Retrieve the monetary amount (in millions USD) that corresponds to a single
    (commitment_type, year_bucket) pair.

    If no record is found, the function returns None.
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT amount_musd
                   FROM commitments
                  WHERE commitment_type = ?
                    AND year_bucket = ?""",
            (commitment_type.lower(), year_bucket),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])
