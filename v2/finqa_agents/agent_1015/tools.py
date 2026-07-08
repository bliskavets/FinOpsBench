import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

#######################################################################
# The finance-analysis helper API that an autonomous agent can call.  #
# Each tool is a small, single-purpose function that hides the SQL     #
# layer and returns Python primitives.                                #
#######################################################################

def _get_connection(db_path: str = _DB_PATH):
    """Create a read-only connection to the sqlite database."""
    # `uri=True` allows us to open the file in read-only mode which is
    # enough for this analytical task and prevents accidental writes by
    # an agent.
    return sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)

# ------------------------------------------------------------------
#  Primary information tools (essential for solving the task)
# ------------------------------------------------------------------

def get_fin48_release_for_audit(audit_id: int) -> Optional[int]:
    """
    Retrieve the amount (in thousands of dollars) of FIN 48 reserve that
    was released as a benefit for the specified audit settlement.

    Parameters
    ----------
    audit_id : int
        Identifier of the audit settlement (e.g. 1 for the 2003-2004 IRS audit).

    Returns
    -------
    Optional[int]
        Positive integer representing the released reserve (benefit) in
        thousands. Returns None if the audit_id is not found.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT fin48_release_thousand FROM audit_settlements WHERE audit_id = ?;",
        (audit_id,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_accrued_interest_for_audit(audit_id: int) -> Optional[int]:
    """
    Retrieve the accrued interest amount (in thousands of dollars)
    associated with a particular audit settlement.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT accrued_interest_thousand FROM audit_settlements WHERE audit_id = ?;",
        (audit_id,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_net_interest_penalty_for_year(year: int) -> Optional[int]:
    """
    Return the company-wide net interest and penalty amount recognised
    for the given fiscal year (in thousands of dollars).  A negative
    value indicates a net benefit, whereas a positive value indicates a
    net expense.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT net_interest_penalty_thousand FROM year_interest_penalties WHERE fiscal_year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ------------------------------------------------------------------
#  Convenience / derived data tool (optional for the agent)          #
# ------------------------------------------------------------------

def list_available_audit_ids():
    """Return a list of audit IDs present in the database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT audit_id FROM audit_settlements ORDER BY audit_id;")
    ids = [row[0] for row in cur.fetchall()]
    conn.close()
    return ids
