import os
import sqlite3
from typing import List

DB_PATH = os.getenv("FIN_DB_PATH", "synthetic_finance.db")

# ------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ------------------------------------------------------------------

def _open_conn():
    """Open a read-only connection to the finance database."""
    # The URI trick forces the connection to be read-only which is enough for
    # the purposes of the tools and prevents accidental writes.
    uri_path = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


def _fetch_single_int(query: str, params: tuple) -> int:
    """Run a query that is expected to return exactly one integer cell."""
    with _open_conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in the database.")
        return int(row[0])

# ------------------------------------------------------------------
# Public tool functions
# ------------------------------------------------------------------

def list_case_activity_labels() -> List[str]:
    """
    Return a list of the descriptive labels that appear in the asbestos case
    activity table (e.g. "As of December 31 2009", "Case adjustments", etc.).
    The order of the labels follows the order in which they were inserted.
    """
    with _open_conn() as conn:
        cur = conn.execute("SELECT label FROM case_activity ORDER BY id;")
        return [row[0] for row in cur.fetchall()]


def get_case_value(label: str) -> int:
    """
    Given an exact label (case-insensitive) from the asbestos case activity
    disclosure, return the associated integer value.  For example, passing
    "As of December 31 2009" returns 526 for the synthetic data set.
    """
    query = "SELECT value FROM case_activity WHERE LOWER(label) = LOWER(?)"
    return _fetch_single_int(query, (label,))


def compute_difference(initial: int, final: int) -> int:
    """
    Compute the change between two integer amounts.

    Parameters
    ----------
    initial : int
        The beginning balance.
    final : int
        The ending balance.

    Returns
    -------
    int
        The net change, calculated as final − initial.  A negative result
        indicates a net decrease.
    """
    return final - initial
