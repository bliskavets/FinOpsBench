import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_connection():
    """Internal helper – open a read-only connection to the SQLite DB."""
    # URI with immutable=1 opens the DB in read-only mode which is safer for tools
    return sqlite3.connect(f"file:{DB_PATH.as_posix()}?immutable=1", uri=True)


# ---------------------------------------------------------------------------
#  Public tool functions – these are the APIs an agent can invoke.
# ---------------------------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return a list with the names of every equity-compensation plan in the DB.

    Useful for an agent to discover available plans before selecting a specific
    one to inspect in more detail.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT plan_name FROM plan_stocks ORDER BY plan_id;")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]


def get_plan_shares_kt(plan_name: str) -> int:
    """Given a plan name, return the number of shares (in thousands) reserved.

    Parameters
    ----------
    plan_name : str
        The exact name of the plan for which the caller wants the share count.

    Returns
    -------
    int
        Shares reserved for the plan, expressed in *thousands* of shares.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT shares_kt FROM plan_stocks WHERE plan_name = ?;", (plan_name,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Plan name not found: {plan_name}")
    return row[0]


def sum_total_shares_kt() -> int:
    """Return the total shares (in thousands) reserved across all plans."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT SUM(shares_kt) FROM plan_stocks;")
    total, = cur.fetchone()
    conn.close()
    return total
