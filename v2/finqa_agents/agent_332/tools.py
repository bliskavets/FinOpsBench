import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


@lru_cache(maxsize=1)
def _get_conn():
    """Return a cached connection to the sqlite DB."""
    return sqlite3.connect(DB_PATH)


def get_activity_amount(label: str) -> int:
    """Return the signed amount (in thousands USD) for the specified accrual activity label.

    Parameters
    ----------
    label : str
        Exact text of the activity label (e.g. "balance at may 31 2012", "payments").

    Returns
    -------
    int
        The numeric amount recorded for the given label.  Positive numbers denote
        increases to the accrual, negative numbers denote reductions / cash
        out-flows.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT amount FROM fraud_accrual_activity WHERE LOWER(label)=LOWER(?) LIMIT 1;",
        (label,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No activity line found for label: {label}")
    return row[0]


def list_all_activity_labels() -> list[str]:
    """Return the list of all activity labels available in the accrual activity table.
    This can help the agent discover which labels are present before requesting
    a specific amount.
    """
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT label FROM fraud_accrual_activity ORDER BY id;")
    return [row[0] for row in cur.fetchall()]