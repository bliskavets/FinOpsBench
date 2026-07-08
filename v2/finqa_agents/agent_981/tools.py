import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # The DB file name that the generator script produces


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Internal helper to execute a read-only query against the sqlite DB."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# ---------------------------------------------------------------------------
# Primary tools that are actually useful for answering the question
# ---------------------------------------------------------------------------

def get_capital_lease_payment(year_label: str) -> Optional[int]:
    """
    Return the amount (in thousands of USD) of the capital-lease payment that
    corresponds to the supplied year label.

    Parameters
    ----------
    year_label: str
        A label such as "2016", "2017", "2020", or "thereafter".

    Returns
    -------
    Optional[int]
        The payment amount associated with that label, or None if the label is
        not found.
    """
    rows = _query_db(
        "SELECT amount FROM capital_lease_payments WHERE LOWER(label)=LOWER(?) LIMIT 1;",
        (year_label,),
    )
    return rows[0][0] if rows else None


def get_total_minimum_lease_payments() -> int:
    """
    Fetch the total minimum lease payments figure that appears in the disclosure
    (in thousands of USD).
    """
    rows = _query_db(
        "SELECT amount FROM capital_lease_payments WHERE LOWER(label)=LOWER('total minimum lease payments') LIMIT 1;"
    )
    if not rows:
        raise RuntimeError("Total minimum lease payments not found in database.")
    return rows[0][0]


# ---------------------------------------------------------------------------
# Supplementary / distraction tools (not required to reach the answer)
# ---------------------------------------------------------------------------

def list_all_payment_labels() -> List[str]:
    """Return a list of every payment label stored in the database."""
    rows = _query_db("SELECT label FROM capital_lease_payments ORDER BY id;")
    return [r[0] for r in rows]


def get_raw_capital_lease_payments() -> List[Tuple[str, int]]:
    """
    Return every row in the capital_lease_payments table as a list of tuples
    (label, amount). Mainly intended for exploratory analysis.
    """
    return _query_db("SELECT label, amount FROM capital_lease_payments ORDER BY id;")


__all__ = [
    "get_capital_lease_payment",
    "get_total_minimum_lease_payments",
    "list_all_payment_labels",
    "get_raw_capital_lease_payments",
]