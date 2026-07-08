import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Utility helpers (internal – not intended to be used directly by the agent)
# -----------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Execute a SELECT that is expected to return a single row; return first column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data found for supplied parameters")
    return row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Execute a SELECT that can return multiple rows; return the entire result set."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# -----------------------------------------------------------------------------
# Public agent-facing tools
# -----------------------------------------------------------------------------

def list_available_years(contract_type: str) -> List[int]:
    """Return the list of fiscal years for which unrealised derivative loss balances
    are stored in the database for a given contract type.
    Example use-case: an agent can discover which years need to be investigated.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT year
        FROM derivative_unrealized_losses
        WHERE contract_type = ?
        ORDER BY year
        """,
        (contract_type,),
    )
    return [r[0] for r in rows]


def get_unrealized_loss_balance(contract_type: str, year: int) -> int:
    """Fetch the balance (in thousands of USD) of unrealised losses that were included
    in accumulated other comprehensive loss for a specific contract type in a
    specified year (e.g. 2008 or 2009).
    """
    balance = _fetch_one(
        """
        SELECT balance_kusd
        FROM derivative_unrealized_losses
        WHERE contract_type = ? AND year = ?
        """,
        (contract_type, year),
    )
    return int(balance)

# List of names that will be exposed to the agent framework
__all__ = [
    "list_available_years",
    "get_unrealized_loss_balance",
]
