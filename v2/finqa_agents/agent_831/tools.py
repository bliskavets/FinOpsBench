import os
import sqlite3
from typing import Optional

"""
A lightweight toolset that exposes high-level read-only helpers on top of the
synthetic_finance.db database created in the previous step.  These helpers are
meant to be composed by an agent in order to compute answers.  No helper
returns the final answer outright – the agent must combine their outputs.
"""

# The database location may be overridden through the environment variable
# `SYNTHETIC_FINANCE_DB`.  Otherwise we fall back to the default file name
# used by the generator.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    # The URI format with mode=ro guarantees we open the DB read-only.  If the
    # file does not exist it will raise an OperationalError, which is fine –
    # the surrounding framework is expected to create the DB first.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools – every function below is considered a tool the agent can call.
# ---------------------------------------------------------------------------

def fetch_total_for_obligation(obligation_type: str) -> Optional[int]:
    """Return the *total* amount (all years combined) for the given obligation.

    Parameters
    ----------
    obligation_type : str
        The obligation name (case-insensitive), e.g. "purchase obligations" or
        "operating leases".

    Returns
    -------
    Optional[int]
        The total amount expressed in whole US dollars, or ``None`` if the
        obligation type does not exist in the database.
    """
    sql = """
        SELECT total_amount_usd
          FROM commitments
         WHERE lower(obligation_type) = lower(?)
    """
    with _get_connection() as conn:
        cur = conn.execute(sql, (obligation_type,))
        row = cur.fetchone()
    return row[0] if row else None


def fetch_overall_commitments_total() -> int:
    """Return the grand total of all contractual obligations (row labelled 'total')."""
    total = fetch_total_for_obligation("total")
    if total is None:
        raise ValueError("Grand total row not found in commitments table.")
    return total
