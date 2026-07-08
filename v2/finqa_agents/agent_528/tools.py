import os
import sqlite3
from typing import List, Tuple, Optional

# By default we assume the synthetic DB is created with the default name in the
# working directory.  Users can override this by setting the environment
# variable ``SYNTHETIC_FINANCE_DB`` to the appropriate path.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

#######################################################################
# Utility helpers (not exposed as tools – internal use only)
#######################################################################

def _get_connection() -> sqlite3.Connection:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Could not locate the synthetic finance database at '{DB_PATH}'. "
            "Make sure you have executed synthetic_db_generator.py first or set "
            "the 'SYNTHETIC_FINANCE_DB' environment variable to the correct path."
        )
    return sqlite3.connect(DB_PATH)

#######################################################################
# TOOL 1
#######################################################################

def get_aro_balance_by_label(label_query: str) -> Optional[int]:
    """Retrieve the ARO balance (in millions) for an exact *label*.

    Parameters
    ----------
    label_query : str
        The exact text of the balance label, e.g. "balance at january 1 2009".

    Returns
    -------
    Optional[int]
        The balance in millions if the label exists, otherwise ``None``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_millions
        FROM aro_balances
        WHERE LOWER(label) = LOWER(?)
        """,
        (label_query,),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else int(row[0])

#######################################################################
# TOOL 2
#######################################################################

def list_aro_balances_between(start_date: str, end_date: str) -> List[Tuple[str, int]]:
    """Return all ARO balances between (and including) *start_date* and *end_date*.

    The dates must be given in ISO format (YYYY-MM-DD). The result is a list of
    tuples ``(balance_date, balance_millions)`` sorted by *balance_date*.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT balance_date, balance_millions
        FROM aro_balances
        WHERE balance_date BETWEEN ? AND ?
        ORDER BY balance_date
        """,
        (start_date, end_date),
    )
    rows = cur.fetchall()
    conn.close()
    return [(date_str, int(bal)) for (date_str, bal) in rows]

#######################################################################
# TOOL 3
#######################################################################

def describe_available_aro_balance_labels() -> List[str]:
    """Return a list of all balance *labels* present in the database.

    An agent can call this helper to discover the exact label strings that can
    subsequently be fed into ``get_aro_balance_by_label``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT label FROM aro_balances ORDER BY balance_date")
    rows = cur.fetchall()
    conn.close()
    return [row[0] for row in rows]
