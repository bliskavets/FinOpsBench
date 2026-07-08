import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"

# ------------- Internal helpers -------------

def _connect():
    """Helper to get a read-only connection to the synthetic finance DB."""
    # SQLite URI for read-only mode – this prevents accidental writes by an agent.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ------------- Public tool functions -------------

def list_maturity_buckets() -> List[str]:
    """
    Return a list of the textual labels that identify each maturity bucket in the
    company’s long-term debt schedule (e.g. "2011", "2012", …, "thereafter").
    Use this if you want to discover what buckets exist before requesting a
    specific amount.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year_label FROM maturities ORDER BY rowid;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_maturity_amount(bucket_label: str) -> Optional[int]:
    """
    Retrieve the cash amount (in thousands of dollars) that is scheduled to
    mature in the specified bucket (year or the label "thereafter"). If the
    label does not exist, the function returns None.

    Parameters
    ----------
    bucket_label : str
        The textual label of the maturity bucket, e.g. "2011".
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM maturities WHERE year_label = ?;",
            (bucket_label,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_total_cash_obligations() -> int:
    """
    Return the total cash obligations (in thousands of dollars) for the company’s
    long-term debt schedule. This value represents the sum of all maturity
    buckets before unamortized discounts / premiums.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT total_cash_obligations FROM totals WHERE id = 1;")
        row = cur.fetchone()
    return row[0]
