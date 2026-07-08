import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################################################
# Helper – obtain a connection (read-only) to the database #
############################################################

def _get_conn():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # URI mode with immutable=1 prevents accidental writes
    uri_path = f"file:{DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri_path, uri=True)

#############################################
# Public tools that an agent can rely upon. #
#############################################

def list_future_sponsorship_buckets() -> List[str]:
    """Return the time buckets (years / ranges) for which minimum sponsorship payments are disclosed."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT year_bucket FROM future_sponsorship_payments ORDER BY year_bucket")
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_future_sponsorship_amount(bucket: str) -> int:
    """Given a time bucket (e.g. '2018' or '2022 and thereafter'), return the minimum sponsorship payment amount (in thousands USD)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM future_sponsorship_payments WHERE year_bucket = ?",
        (bucket,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown time bucket: {bucket}")
    return row[0]


def get_total_future_minimum_payments() -> int:
    """Return the total future minimum sponsorship and other payments amount disclosed (in thousands USD)."""
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_thousands FROM disclosure_totals WHERE key = 'total_future_minimum'"
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total minimum payments not found in database")
    return row[0]
