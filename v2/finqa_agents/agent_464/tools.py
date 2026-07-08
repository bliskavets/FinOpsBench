import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# tools.py  (STEP-3)
# ---------------------------------------------------------------------------
# These tools offer a small, human-readable API on top of the underlying
# SQLite database created by `synthetic_db_generator.py`.  They purposefully
# expose *only* the narrow slices of data that are needed to reason about the
# quarterly principal payment schedule described in the scenario.  Direct SQL
# access is **not** provided.
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db")

###########################################################################
# Helper utilities (hidden from the agent)
###########################################################################

def _open_conn():
    """Return a read-only connection to the synthetic finance database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected database `synthetic_finance.db` not found. "
            "Run `synthetic_db_generator.py` first."
        )
    # SQLite URI with query parameter `mode=ro` opens the DB in read-only mode.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

###########################################################################
# Public tools
###########################################################################


def list_effective_years(start_year: int, end_year: int) -> List[int]:
    """
    Return a list of all *distinct* years for which a new principal-payment
    level becomes effective within the inclusive range `[start_year, end_year]`.

    Example
    -------
    >>> list_effective_years(2008, 2011)
    [2008, 2010, 2011]
    """
    query = (
        "SELECT effective_year FROM loan_principal_terms "
        "WHERE effective_year BETWEEN ? AND ? ORDER BY effective_year;"
    )
    with _open_conn() as conn:
        rows = conn.execute(query, (start_year, end_year)).fetchall()
    return [row[0] for row in rows]


def get_principal_payment_amount(year: int) -> Optional[int]:
    """
    For a given *effective* year, return the scheduled quarterly principal
    payment amount (in USD millions).

    If the supplied year does **not** correspond to a year in which a new
    payment level starts, the function returns `None`.

    Example
    -------
    >>> get_principal_payment_amount(2010)
    10
    """
    query = (
        "SELECT amount_million FROM loan_principal_terms "
        "WHERE effective_year = ?;"
    )
    with _open_conn() as conn:
        row = conn.execute(query, (year,)).fetchone()
    return None if row is None else row[0]


def describe_principal_schedule() -> List[Dict[str, int]]:
    """
    Convenience helper that returns the entire principal-payment schedule as a
    list of dictionaries of the form `{"year": <int>, "amount_million": <int>}`.
    This function can be used by an agent to explore the dataset before narrowing
    down to the relevant years.
    """
    query = "SELECT effective_year, amount_million FROM loan_principal_terms ORDER BY effective_year;"
    with _open_conn() as conn:
        rows = conn.execute(query).fetchall()
    return [{"year": y, "amount_million": amt} for (y, amt) in rows]