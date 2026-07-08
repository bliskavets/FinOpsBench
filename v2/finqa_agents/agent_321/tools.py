import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
A collection of helper tools that provide *abstracted* access to the synthetic
finance database.  These helpers deliberately hide raw SQL from the agent and
expose only high-level, human-readable operations that might be useful for
financial analysis questions.

IMPORTANT:  No function here discloses the full content of the database.
They only expose just enough information for an agent to reason toward the
answer while still requiring several reasoning hops.
"""

# Location of the SQLite database (created by `synthetic_db_generator.py`).
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal utility (not exposed as a tool) -----------------------------------
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: Tuple = ()) -> List[Tuple]:
    """Execute *sql* against the SQLite DB and return *all* rows."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"The database file '{DB_PATH}' does not exist. You must run "
            "synthetic_db_generator.py first."
        )

    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row  # Enable named access if needed
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools ---------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_business_units() -> List[str]:
    """Return the names of all business units stored in the database."""
    rows = _run_query("SELECT name FROM business_units ORDER BY name ASC")
    return [row["name"] for row in rows]


def get_operating_profit_increases(unit_name: str) -> List[Tuple[int, float]]:
    """Return all *positive* operating-profit changes for *unit_name*.

    Each element in the returned list is a tuple (year, amount_million).
    The list is ordered by year ascending.
    """
    rows = _run_query(
        """
        SELECT year, amount_million
        FROM profit_changes pc
        JOIN business_units bu ON bu.id = pc.business_unit_id
        WHERE bu.name = ?
          AND pc.metric = 'operating_profit'
          AND pc.amount_million > 0
        ORDER BY year ASC
        """,
        (unit_name,),
    )
    return [(row["year"], row["amount_million"]) for row in rows]


def get_latest_operating_profit_increase(unit_name: str) -> Optional[float]:
    """Return the most recent *positive* operating-profit increase (in millions)
    for the specified *unit_name*.  If no such record exists, None is returned.
    """
    rows = _run_query(
        """
        SELECT amount_million
        FROM profit_changes pc
        JOIN business_units bu ON bu.id = pc.business_unit_id
        WHERE bu.name = ?
          AND pc.metric = 'operating_profit'
          AND pc.amount_million > 0
        ORDER BY year DESC
        LIMIT 1
        """,
        (unit_name,),
    )
    if not rows:
        return None
    return rows[0]["amount_million"]
