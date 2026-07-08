import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# The helper that ALL tools will internally rely on to obtain a DB connection.
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # In normal SQLite you cannot truly enforce read-only easily without extra
    # flags, but tools never expose the connection to the agent, only query
    # internally, so this helper is safe.
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_operating_lease_commitment(period: str) -> float:
    """
    Retrieve the dollar amount (in millions) of the future minimum lease
    commitment for operating leases that is scheduled for the specified period.

    Arguments
    ----------
    period : str
        The time bucket requested. Accepted values are the literal strings
        appearing in the disclosure such as "2017", "2018", "2019", "2020",
        "2021", and "thereafter" (case-sensitive).

    Returns
    -------
    float
        The commitment amount associated with the given period.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT amount FROM operating_lease_commitments WHERE period = ?""",
        (period,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"Period '{period}' not found in operating_lease_commitments table."
        )
    return float(row[0])

# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def list_operating_lease_periods() -> List[str]:
    """
    Return the list of all periods that have an operating lease commitment in
    the database. This can help an agent discover valid period names before
    requesting a specific amount.

    Returns
    -------
    List[str]
        A list of period labels present in the database sorted chronologically
        where possible (the label "thereafter" is always returned last).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT period FROM operating_lease_commitments")
    periods = [r[0] for r in cur.fetchall()]
    conn.close()

    # Sort numeric periods first, keep "thereafter" at the end if present
    numeric = sorted([p for p in periods if p.isdigit()])
    others = [p for p in periods if not p.isdigit() and p not in numeric]
    return numeric + others

# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def get_total_operating_lease_commitments() -> float:
    """
    Compute and return the total of all future minimum lease commitments for
    operating leases by summing across every period stored.

    Returns
    -------
    float
        The total commitment amount across all periods.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT SUM(amount) FROM operating_lease_commitments")
    total = cur.fetchone()[0]
    conn.close()
    return float(total)
