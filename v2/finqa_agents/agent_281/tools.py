import os
import sqlite3
from typing import List, Dict, Optional

"""
This file exposes a small set of high-level helper functions ("tools") that an
agent can call to reason about the Softer acquisition.  The tools provide
read-only access to the underlying SQLite database **without** exposing raw SQL
or table names, thereby forcing the agent to plan which tool to call and in
what order.

All tools look for the database file at the location specified by the
SYNTHETIC_FINANCE_DB environment variable.  If that variable is not set, the
path defaults to "synthetic_finance.db" (the filename used by the database
generator).
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _connect():
    """Helper that returns a read-only connection to the SQLite database."""
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
#  Tool 1 – look up an acquisition record by the target company's name
# ---------------------------------------------------------------------------

def get_acquisition_id(company_name: str) -> Optional[int]:
    """Return the internal acquisition ID for the specified company.

    Parameters
    ----------
    company_name : str
        The legal name of the company that was acquired (e.g., "So.f.ter S.p.A.").

    Returns
    -------
    Optional[int]
        The integer ID of the acquisition if found; otherwise ``None``.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id FROM acquisitions WHERE LOWER(company_name) = LOWER(?)", (company_name,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
#  Tool 2 – compute the total dollar amount of **hard** assets for an acquisition
# ---------------------------------------------------------------------------

def get_total_hard_assets_usd(acquisition_id: int) -> float:
    """Return the aggregate $ (millions) value of assets flagged as hard assets.

    A "hard asset" in this context refers to tangible long-lived assets
    (specifically property, plant & equipment).  The flag is stored in the
    database so the definition can evolve without changing tool logic.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(amount_mil_usd)
        FROM asset_breakdown
        WHERE acquisition_id = ? AND is_hard_asset = 1
        """,
        (acquisition_id,),
    )
    val = cur.fetchone()[0] or 0.0
    conn.close()
    return val


# ---------------------------------------------------------------------------
#  Tool 3 – compute the total assets acquired (all categories)
# ---------------------------------------------------------------------------

def get_total_assets_usd(acquisition_id: int) -> float:
    """Return the total fair value (in $ millions) of *all* assets acquired."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT SUM(amount_mil_usd)
        FROM asset_breakdown
        WHERE acquisition_id = ?
        """,
        (acquisition_id,),
    )
    val = cur.fetchone()[0] or 0.0
    conn.close()
    return val


# ---------------------------------------------------------------------------
#  Tool 4 – retrieve a human-readable breakdown (optional helper for an agent)
# ---------------------------------------------------------------------------

def list_asset_categories(acquisition_id: int) -> List[Dict[str, str]]:
    """Return the detailed asset line items for the given acquisition.

    Each list element is a dict with the keys:
        - category : str
        - amount_mil_usd : float
        - is_hard_asset : int (1 or 0)

    While not strictly required to compute the final answer, this helper can
    assist an agent in understanding what constitutes a hard asset.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT asset_category, amount_mil_usd, is_hard_asset
        FROM asset_breakdown
        WHERE acquisition_id = ?
        ORDER BY id
        """,
        (acquisition_id,),
    )
    rows = cur.fetchall()
    conn.close()

    return [
        {
            "category": r[0],
            "amount_mil_usd": float(r[1]),
            "is_hard_asset": int(r[2]),
        }
        for r in rows
    ]


# A simple registry that smol-agents (or another orchestration layer) can use
# to discover callable tool functions automatically.

__all__ = [
    "get_acquisition_id",
    "get_total_hard_assets_usd",
    "get_total_assets_usd",
    "list_asset_categories",
]
