"""tools.py
---------------------------------------------------------------------
Collection of high-level helper functions ("tools") that an agent can
invoke in order to retrieve specific pieces of information from the
synthetic finance database generated in the previous step.

The agent is NOT allowed to execute raw SQL; these functions provide the
only gateway to the underlying data.  Each function is intentionally
narrow in scope so that solving the full task requires composing several
calls (multi-hop reasoning).
---------------------------------------------------------------------
"""

import sqlite3
from pathlib import Path
from typing import Optional

# ------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ------------------------------------------------------------------

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Synthetic database not found at {_DB_PATH}. Run the generator first."
        )
    # The URI mode=ro opens the DB read-only so agents cannot mutate it.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ------------------------------------------------------------------
# Publicly exposed tools
# ------------------------------------------------------------------

def get_amount_for_commitment_and_year(description: str, fiscal_year: int) -> Optional[float]:
    """Return the commitment amount (in millions of USD) for a given description and fiscal year.

    Arguments
    ---------
    description : str
        The commitment type, e.g. "capital leases", "operating leases", etc.
    fiscal_year : int
        The fiscal year of interest (e.g. 2016).

    Returns
    -------
    float | None
        The numeric amount in millions if available, otherwise None.
    """
    query = """
        SELECT amount_millions
          FROM commitment_amounts
         WHERE lower(description) = lower(?)
           AND fiscal_year = ?
        LIMIT 1;
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (description, fiscal_year))
        row = cur.fetchone()
        return row[0] if row else None


def get_total_commitment_amount(description: str) -> Optional[float]:
    """Return the total of all scheduled amounts for a given commitment description.

    The total is the sum across every fiscal year (including the catch-all
    "thereafter" bucket which is stored under fiscal_year = 9999).
    """
    query = """
        SELECT SUM(amount_millions)
          FROM commitment_amounts
         WHERE lower(description) = lower(?);
    """
    with _get_connection() as conn:
        cur = conn.execute(query, (description,))
        row = cur.fetchone()
        return row[0] if row and row[0] is not None else None


# ------------------------------------------------------------------
# Convenience alias (not strictly required but handy for agents)
# ------------------------------------------------------------------

def list_available_commitment_types() -> list[str]:
    """Return a list of all distinct commitment descriptions stored in the DB."""
    query = "SELECT DISTINCT description FROM commitment_amounts ORDER BY description;"
    with _get_connection() as conn:
        cur = conn.execute(query)
        return [r[0] for r in cur.fetchall()]