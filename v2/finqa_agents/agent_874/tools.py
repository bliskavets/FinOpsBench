import sqlite3
from pathlib import Path
from typing import Optional, List

DB_PATH = Path("synthetic_finance.db")

def _get_connection() -> sqlite3.Connection:
    """Internal helper to open a read-only connection to the finance DB."""
    # The URI mode=ro keeps the connection read-only (safety for the agent).
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def get_obligation_amount_millions(obligation_type: str, as_of_date: str = "2017-12-30") -> Optional[int]:
    """Return the total amount (in millions) for the specified obligation type on a given date.

    Parameters
    ----------
    obligation_type : str
        The obligation category to look up, e.g. "capital purchase obligations".
    as_of_date : str, optional
        Snapshot date in ISO format (YYYY-MM-DD). Defaults to the scenario date 2017-12-30.

    Returns
    -------
    Optional[int]
        The amount in millions if the row exists, otherwise None.
    """
    query = (
        "SELECT total_amount_millions FROM contractual_obligations "
        "WHERE LOWER(obligation_type) = LOWER(?) AND as_of_date = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (obligation_type, as_of_date))
        row = cur.fetchone()
    return row[0] if row else None


def get_total_contractual_obligations(as_of_date: str = "2017-12-30") -> Optional[int]:
    """Return the grand total of all contractual obligations (in millions) for the given date."""
    query = (
        "SELECT total_amount_millions FROM contractual_obligations "
        "WHERE LOWER(obligation_type) = 'total' AND as_of_date = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (as_of_date,))
        row = cur.fetchone()
    return row[0] if row else None


def list_available_obligation_types(as_of_date: str = "2017-12-30") -> List[str]:
    """Return the list of obligation types recorded for the specified date.

    This helper can be useful for exploration but is **not** required to compute
    the final answer directly.
    """
    query = "SELECT obligation_type FROM contractual_obligations WHERE as_of_date = ?"
    with _get_connection() as conn:
        cur = conn.execute(query, (as_of_date,))
        types = [row[0] for row in cur.fetchall()]
    return types