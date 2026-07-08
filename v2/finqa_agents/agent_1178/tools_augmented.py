import os
import sqlite3
from typing import List, Dict

"""
Augmented tool-set for the synthetic finance environment
=======================================================
These helpers sit on top of the more elaborate database produced by
`synthetic_db_generator_augmented.py`.  They purposely expose *partial* views
of the data so that answering the task requires multiple tool calls.

Key tables used
--------------
companies(id, name)
obligation_snapshots(id, company_id, fiscal_year, snapshot_date, obligation_millions)
obligation_components(id, snapshot_id, component_type, amount_millions)
"""

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level DB connector
# ---------------------------------------------------------------------------


def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic DB (when possible)."""
    # Best-effort read-only open (URI mode works only when DB already exists)
    if os.path.exists(DB_PATH):
        return sqlite3.connect(DB_PATH)
    # Fall-back (e.g. when the env var contains URI flags)
    return sqlite3.connect(DB_PATH, uri=True)


# ---------------------------------------------------------------------------
# Company-centric helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return the list of company names available in the synthetic database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM companies ORDER BY name;")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def _get_company_id(name: str) -> int:
    """Internal resolver from company name → primary-key id."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM companies WHERE name = ?;", (name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Company '{name}' not found in the synthetic database.")
    return row[0]


# ---------------------------------------------------------------------------
# Obligation snapshot level helpers
# ---------------------------------------------------------------------------

def get_snapshot_id(company_name: str, fiscal_year: int) -> int:
    """Return the *snapshot_id* for a given company & fiscal year (31-Dec).

    Parameters
    ----------
    company_name : str
        Exact name as stored in the DB (case sensitive).
    fiscal_year : int
        The calendar year end (e.g. 2003).

    Returns
    -------
    int
        The primary-key id of the obligation_snapshots row matching the query.
    """
    company_id = _get_company_id(company_name)
    # We purposefully match on fiscal_year (not date) so that the caller does
    # not receive the total value directly.
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT id
        FROM obligation_snapshots
        WHERE company_id = ? AND fiscal_year = ?;
        """,
        (company_id, fiscal_year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No obligation snapshot for {company_name} in fiscal year {fiscal_year}."
        )
    return row[0]


def list_component_types(snapshot_id: int) -> List[str]:
    """Return the list of component_type values available for a snapshot."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT component_type
        FROM obligation_components
        WHERE snapshot_id = ?;
        """,
        (snapshot_id,),
    )
    types = [row[0] for row in cur.fetchall()]
    conn.close()
    return types


def get_component_amount(snapshot_id: int, component_type: str) -> int:
    """Return the amount (in millions) for a specific component of a snapshot."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
        FROM obligation_components
        WHERE snapshot_id = ? AND component_type = ?;
        """,
        (snapshot_id, component_type),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Component '{component_type}' not found for snapshot id {snapshot_id}."
        )
    return row[0]


def get_all_component_amounts(snapshot_id: int) -> Dict[str, int]:
    """Return a dict mapping component_type → amount for one snapshot."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT component_type, amount_millions
        FROM obligation_components
        WHERE snapshot_id = ?;
        """,
        (snapshot_id,),
    )
    data = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return data


# ---------------------------------------------------------------------------
# Generic arithmetic helper (re-exported from initial tool-set for convenience)
# ---------------------------------------------------------------------------

def add_numbers(numbers: List[int]) -> int:
    """Return the sum of a list of integers.

    Kept as a separate tool to encourage multi-hop reasoning: the agent must
    fetch several pieces first and then call this helper to aggregate them.
    """
    return sum(numbers)


# ---------------------------------------------------------------------------
# Extra (potentially distracting) helpers
# ---------------------------------------------------------------------------

def get_average_obligation(company_name: str) -> float:
    """Return the arithmetic mean of *all* recorded year-end obligations for a company.
    This helper is *not* required to solve the main task but may confuse an agent.
    """
    company_id = _get_company_id(company_name)
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT AVG(obligation_millions)
        FROM obligation_snapshots
        WHERE company_id = ?;
        """,
        (company_id,),
    )
    avg_val = cur.fetchone()[0]
    conn.close()
    return float(avg_val)
