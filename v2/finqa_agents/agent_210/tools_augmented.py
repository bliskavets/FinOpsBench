"""tools_augmented.py –– Richer toolset for the augmented synthetic finance DB
--------------------------------------------------------------------------
These functions constitute the **public toolbox** that an autonomous agent is
allowed to call.  They offer *abstract* access to the underlying database – an
agent never manipulates SQL directly.

A deliberate design choice is to make answering the target question achievable
only through a **multi-hop path**:
    1. Translate a calendar year into an internal `period_id`.
    2. Obtain the *decrease* amount for that period via a movement-access tool.
    3. Obtain the *end-balance* for that same period via a balance-access tool.
    4. Perform the final arithmetic in agent code.

Additional, non-essential (distractor) tools are provided to add breadth to the
API surface and increase the search space for the agent.  None of the
supplementary tools are required for the optimal solution, yet their presence
remains plausible within the overall financial domain.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Optional, List, Dict, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exported)
# ---------------------------------------------------------------------------

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(_THIS_DIR, "synthetic_finance.db")


def _ensure_db(path: str):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Synthetic finance DB not found at '{path}'.  Have you executed "
            f"`synthetic_db_generator_augmented.py`?"
        )


def _fetchall(query: str, params: Tuple, db_path: str) -> List[Tuple]:
    _ensure_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple, db_path: str):
    rows = _fetchall(query, params, db_path)
    if not rows:
        raise ValueError(f"No data returned for params={params}")
    return rows[0][0]

# ---------------------------------------------------------------------------
# Core tools required to solve the target task
# ---------------------------------------------------------------------------

def get_period_id(year: int, db_path: Optional[str] = None) -> int:
    """Translate a calendar *year* (e.g. 2014) into the internal *period_id*."""
    path = db_path or DEFAULT_DB_PATH
    query = "SELECT id FROM valuation_periods WHERE year = ?;"
    return int(_fetchone(query, (year,), path))


def get_valuation_movement(period_id: int, movement_type: str, *, db_path: Optional[str] = None) -> int:
    """Return the *amount* for a given movement type ("increase" or "decrease")."""
    path = db_path or DEFAULT_DB_PATH
    query = """
        SELECT amount
          FROM valuation_movements
         WHERE period_id = ?
           AND movement_type = ?
    """
    return int(_fetchone(query, (period_id, movement_type), path))


def get_valuation_balance(period_id: int, balance_type: str, *, db_path: Optional[str] = None) -> int:
    """Retrieve the balance amount for `balance_type` ("start_balance" / "end_balance")."""
    path = db_path or DEFAULT_DB_PATH
    query = """
        SELECT amount
          FROM valuation_balances
         WHERE period_id = ?
           AND balance_type = ?
    """
    return int(_fetchone(query, (period_id, balance_type), path))

# ---------------------------------------------------------------------------
# Convenience wrappers (1-hop shortcuts that are *not* absolutely necessary)
# ---------------------------------------------------------------------------

def list_movements_for_year(year: int, *, db_path: Optional[str] = None) -> Dict[str, int]:
    """Return a dictionary of all movement amounts for `year` keyed by type."""
    pid = get_period_id(year, db_path=db_path)
    path = db_path or DEFAULT_DB_PATH
    rows = _fetchall(
        "SELECT movement_type, amount FROM valuation_movements WHERE period_id = ?;",
        (pid,),
        path,
    )
    return {t: int(a) for t, a in rows}


# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not required for the optimal path)
# ---------------------------------------------------------------------------

def get_pension_plan_funding(year: int, db_path: Optional[str] = None) -> float:
    """Return the pension-plan funding figure for a given `year` (noise)."""
    path = db_path or DEFAULT_DB_PATH
    query = "SELECT funding FROM pension_plan_funding WHERE year = ?;"
    return float(_fetchone(query, (year,), path))


def get_average_funding(start_year: int, end_year: int, db_path: Optional[str] = None) -> float:
    """Average pension funding over a range – purely decorative."""
    path = db_path or DEFAULT_DB_PATH
    query = "SELECT AVG(funding) FROM pension_plan_funding WHERE year BETWEEN ? AND ?;"
    return float(_fetchone(query, (start_year, end_year), path))


# Explicit public interface --------------------------------------------------
__all__ = [
    # Core
    "get_period_id",
    "get_valuation_movement",
    "get_valuation_balance",
    # Convenience
    "list_movements_for_year",
    # Distractors
    "get_pension_plan_funding",
    "get_average_funding",
]
