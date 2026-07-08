import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – kept private)
# -----------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple = ()) -> int:
    """Execute a SQL query expected to return a single integer value."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Query returned no result for params: %s" % (params,))
    return int(row[0])

# -----------------------------------------------------------------------------
# Public tool functions (to be used by an agent)
# -----------------------------------------------------------------------------

def get_obligation_total(obligation_name: str) -> int:
    """
   Return the *total contractual payment amount* (in thousands of dollars) for the
    specified obligation.

    Parameters
    ----------
    obligation_name : str
        A case-insensitive textual name of the obligation as it appears in the
        company disclosure (e.g. "operating lease obligations").
    """
    sql = (
        "SELECT total FROM payment_obligations "
        "WHERE obligation = LOWER(?) LIMIT 1"
    )
    return _query_single_value(sql, (obligation_name,))


def get_overall_total_contractual_payment_obligations() -> int:
    """
   Return the *grand total* of all contractual payment obligations disclosed by
    the company (row labelled "total ( 5 )" in the source table).  The figure is
    expressed in *thousands of dollars*.
    """
    sql = (
        "SELECT total FROM payment_obligations "
        "WHERE obligation LIKE 'total (%' LIMIT 1"
    )
    return _query_single_value(sql)


def list_all_obligations() -> List[str]:
    """
   Return a list with the textual descriptions of every obligation present in
    the disclosure (all rows in the payment_obligations table).
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT obligation FROM payment_obligations")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]