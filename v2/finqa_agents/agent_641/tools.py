import sqlite3
from typing import List, Tuple, Optional

"""
This file defines high-level helper tools that an agent can invoke to
retrieve pieces of information needed to reason about the scenario.  The
underlying SQLite database is **not** exposed directly – every tool
encapsulates its own SQL so the agent only sees meaningful financial
concepts.

Database file: ``synthetic_finance.db`` (assumed to be located in the
current working directory).
"""

DB_PATH: str = "synthetic_finance.db"

# Internal utility ------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()) -> Optional[float]:
    """Execute *query* that is expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# PUBLIC TOOLS                                                                
# ---------------------------------------------------------------------------

def list_purchase_obligation_years() -> List[str]:
    """Return all year labels for which unconditional purchase obligations are recorded (excludes the aggregate *total* row)."""
    rows = _fetch_all("SELECT year FROM purchase_obligations WHERE year <> 'total' ORDER BY year;")
    return [r[0] for r in rows]


def get_purchase_obligation_amount(year: str) -> float:
    """Return the monetary amount (in millions of dollars) of unconditional purchase obligations for *year*."""
    value = _fetch_one("SELECT amount FROM purchase_obligations WHERE year = ?;", (year,))
    if value is None:
        raise ValueError(f"No purchase-obligation data for year '{year}'.")
    return float(value)


def get_helium_purchase_obligation_amount() -> float:
    """Return the approximate amount of unconditional purchase obligations that relate specifically to helium purchases."""
    value = _fetch_one("SELECT amount FROM helium_obligations LIMIT 1;")
    if value is None:
        raise RuntimeError("Helium obligation amount not found in database.")
    return float(value)

# Some auxiliary (non-essential) tools that might distract or help an agent --

def get_average_yearly_purchase_obligation() -> float:
    """Return the arithmetic mean of yearly unconditional purchase obligations (years 2017-2021 plus *thereafter*)."""
    rows = _fetch_all("SELECT amount FROM purchase_obligations WHERE year <> 'total';")
    values = [r[0] for r in rows]
    if not values:
        raise RuntimeError("No yearly data to compute average.")
    return sum(values) / len(values)
