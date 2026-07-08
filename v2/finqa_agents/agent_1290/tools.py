import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # every helper connects lazily so unit tests can swap the file


def _connect():
    """Internal helper – opens a read-only connection to the synthetic finance DB."""
    # Using URI mode to guarantee read-only safety; fallback for platforms that do not
    # understand the uri flag is to just open normally.
    try:
        return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Primary tools required to solve the task
# ---------------------------------------------------------------------------

def get_debt_maturity_amount(year_bucket: str) -> int:
    """Return the principal balance (in thousands of USD) scheduled to mature in the given bucket.

    Example buckets contained in the database: "2007", "2008", …, "thereafter".
    If the bucket is not found, the function raises a ValueError.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT amount_thousands FROM debt_maturities WHERE year_bucket = ?;", (year_bucket,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No maturity data found for bucket: {year_bucket}")
    return row[0]


def get_total_debt_maturities() -> int:
    """Return the aggregate principal balance (in thousands of USD) for all maturity buckets."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT amount_thousands FROM debt_totals WHERE metric = 'total_maturities';")
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise RuntimeError("Total maturities metric not found in database.")
    return row[0]

# ---------------------------------------------------------------------------
# Convenience / exploration helpers (may or may not be used by an agent)
# ---------------------------------------------------------------------------

def list_debt_maturity_buckets() -> List[str]:
    """Return a list of all maturity bucket labels present in the dataset."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT year_bucket FROM debt_maturities ORDER BY year_bucket;")
    buckets = [row[0] for row in cur.fetchall()]
    conn.close()
    return buckets
