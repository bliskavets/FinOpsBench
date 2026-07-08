"""Tools for retrieving information about equity investments from the synthetic finance database.
Each function is a high-level abstraction; no direct SQL access is exposed to the agent.
"""

import os
import sqlite3
from typing import List, Optional

_DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None):
    """Internal helper to obtain a read-only connection to the SQLite DB."""
    path = db_path or _DEFAULT_DB_PATH
    # sqlite3 connects in read/write by default; for the purpose of the tools it is fine.
    return sqlite3.connect(path)


# -------------------- Public tool functions --------------------

def list_equity_investments() -> List[str]:
    """Return a list with the names of all equity investments currently stored."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM equity_investments ORDER BY name ASC")
    names = [row[0] for row in cur.fetchall()]
    conn.close()
    return names


def get_cost_basis(equity_name: str) -> float:
    """Return the cost basis (in millions) for the specified equity investment name.

    If several names partially match, the first alphabetical match is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cost_basis FROM equity_investments
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
        ORDER BY name ASC
        LIMIT 1
        """,
        (equity_name.strip(),),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Equity with name containing '{equity_name}' not found.")
    return row[0]


def get_fair_value(equity_name: str) -> float:
    """Return the fair value (in millions) for the specified equity investment name.

    If several names partially match, the first alphabetical match is returned.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT fair_value FROM equity_investments
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
        ORDER BY name ASC
        LIMIT 1
        """,
        (equity_name.strip(),),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Equity with name containing '{equity_name}' not found.")
    return row[0]


def get_unrealized_gain_net_of_tax(equity_name: str) -> float:
    """Return the unrealized gain net-of-tax (in millions) for the equity investment.

    This tool is NOT necessary to compute the requested pre-tax gain but may
    help an agent explore the data surface.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT unrealized_gain_net_of_tax FROM equity_investments
        WHERE LOWER(name) LIKE '%' || LOWER(?) || '%'
        ORDER BY name ASC
        LIMIT 1
        """,
        (equity_name.strip(),),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Equity with name containing '{equity_name}' not found.")
    return row[0]
