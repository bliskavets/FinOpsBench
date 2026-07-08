import sqlite3
from typing import List, Optional

_DB_PATH = "synthetic_finance.db"  # the DB is guaranteed to be created by the generator


def _run_query(query: str, params: Optional[tuple] = None):
    """Utility function: run a read-only SQL query against the finance DB and
    return all rows.  **Not exposed to the agent** – internal helper only.  """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params or ())
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------  Public Tools  ---------------------------------

def list_incentive_plans() -> List[str]:
    """Return the names of all stock-based incentive plans currently present in
    the finance database.  Useful when you need to iterate over every plan
    rather than hard-coding plan names.
    """
    rows = _run_query("SELECT plan_name FROM incentive_plans")
    return [r[0] for r in rows]


def get_shares_subject_to_outstanding_awards(plan_name: str) -> int:
    """Return the number of shares *subject to outstanding awards* for the
    specified incentive plan.

    Arguments
    ---------
    plan_name : str
        The exact name of the incentive plan as stored in the database.  If the
        plan is not found, 0 is returned so that downstream calculations do not
        crash (agents should still verify the value is non-zero).
    """
    rows = _run_query(
        "SELECT shares_outstanding FROM incentive_plans WHERE plan_name = ?",
        (plan_name,),
    )
    return rows[0][0] if rows else 0


def get_total_shares_subject_to_outstanding_awards() -> int:
    """Return the *total* number of shares subject to outstanding awards across
    *all* incentive plans in the database.  This is handy when you need to
    compute a plan's proportion of the total universe.
    """
    rows = _run_query("SELECT SUM(shares_outstanding) FROM incentive_plans")
    return rows[0][0] if rows and rows[0][0] is not None else 0


# A benign distraction tool – delivers data that is *not* required to answer
# the question but might look tempting to an unwary agent.

def get_shares_available_for_awards(plan_name: str) -> Optional[int]:
    """Return the number of shares still available for new awards under the given
    plan (may be NULL if the disclosure did not provide a figure).  Not needed
    for the current question but potentially useful for other analyses.
    """
    rows = _run_query(
        "SELECT shares_available FROM incentive_plans WHERE plan_name = ?",
        (plan_name,),
    )
    return rows[0][0] if rows else None