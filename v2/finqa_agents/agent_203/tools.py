"""tools.py
This module provides high-level, human-readable helper functions ("tools") that an
agent can call to retrieve specific, business-meaningful facts from the
synthetic_finance.db SQLite database.  The database itself was created by
`synthetic_db_generator.py` in the previous step and contains one table:
`lease_commitments` with the schema
    (id INTEGER PRIMARY KEY,
     fiscal_period TEXT,
     operating_leases_mil REAL,
     capital_leases_mil REAL)
All monetary figures are expressed in millions of dollars.

The tools hide SQL from the agent and isolate it from the database layout so
that the agent works only with domain concepts such as “operating lease
commitment for fiscal 2021”.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: Tuple) -> float:
    """Utility to run a SELECT that returns a single REAL value."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}.  Did you run the DB generator?"
        )
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from the query – check parameters.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_operating_lease_commitment(period: str) -> float:
    """Return the *operating* lease commitment (in millions) for a given fiscal period.

    Example periods: "fiscal 2021", "after fiscal 2024".
    """
    return _fetch_single_value(
        "SELECT operating_leases_mil FROM lease_commitments WHERE fiscal_period = ?", (period,)
    )


def get_capital_lease_commitment(period: str) -> float:
    """Return the *capital* lease commitment (in millions) for a given fiscal period.
    If the period has a dash ("-" in source data) it is stored as 0.0.
    """
    return _fetch_single_value(
        "SELECT capital_leases_mil FROM lease_commitments WHERE fiscal_period = ?", (period,)
    )


def get_total_operating_future_lease_commitments() -> float:
    """Return the total non-cancelable future *operating* lease commitments (in millions)."""
    return _fetch_single_value(
        """
        SELECT operating_leases_mil
        FROM lease_commitments
        WHERE fiscal_period = 'total noncancelable future lease commitments'
        """,
        tuple(),
    )


def get_total_capital_future_lease_commitments() -> float:
    """Return the total non-cancelable future *capital* lease commitments (in millions)."""
    return _fetch_single_value(
        """
        SELECT capital_leases_mil
        FROM lease_commitments
        WHERE fiscal_period = 'total noncancelable future lease commitments'
        """,
        tuple(),
    )

# ---------------------------------------------------------------------------
# Additional (distractor) tool — not required for the solution but available
# ---------------------------------------------------------------------------

def list_available_fiscal_periods() -> List[str]:
    """Return a list of all fiscal periods present in the lease commitments table."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at {DB_PATH}.  Did you run the DB generator?"
        )
    conn = sqlite3.connect(str(DB_PATH))
    cur = conn.cursor()
    cur.execute("SELECT fiscal_period FROM lease_commitments ORDER BY id")
    periods = [row[0] for row in cur.fetchall()]
    conn.close()
    return periods
