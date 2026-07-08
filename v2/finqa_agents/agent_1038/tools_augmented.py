"""tools_augmented.py
Extended toolset built on top of the *augmented* synthetic database.

These are the **only** interfaces that a language-model agent will be able to
use – no direct SQL is exposed.  All amounts are expressed in *millions* of the
plan’s functional currency unless explicitly noted otherwise.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple, Union

_DB_PATH = "synthetic_finance.db"  # default location created by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# PUBLIC TOOLS — these functions constitute the surface available to the agent
# ---------------------------------------------------------------------------

# 1) Discovery helpers -------------------------------------------------------

def list_all_plan_names() -> List[str]:
    """Return human-readable names of every benefit plan represented in the DB."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT plan_name FROM plans ORDER BY plan_name;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_plan_id_by_name(plan_name: str) -> Optional[int]:
    """Map a *plan_name* to its internal numeric identifier.

    Parameters
    ----------
    plan_name : str
        Exact plan name as returned by *list_all_plan_names()*.

    Returns
    -------
    int | None
        The primary-key *plan_id* or *None* if the name is unknown.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT plan_id FROM plans WHERE plan_name = ?;", (plan_name,)
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_plan_metadata(plan_id: int) -> Optional[Dict[str, Union[str, int]]]:
    """Retrieve basic attributes of a plan (region, type, currency)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT plan_name, region, plan_type, currency FROM plans WHERE plan_id = ?;",
            (plan_id,),
        )
        row = cur.fetchone()
    if not row:
        return None
    return {
        "plan_name": row[0],
        "region": row[1],
        "plan_type": row[2],
        "currency": row[3],
    }


# 2) Expected & actual returns ----------------------------------------------

def list_years_with_expected_returns(plan_id: int) -> List[int]:
    """Return years for which an *expected* return figure exists for *plan_id*."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT year FROM expected_returns WHERE plan_id = ? ORDER BY year;", (plan_id,)
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_expected_return_millions(plan_id: int, year: int) -> Optional[float]:
    """Fetch expected return for a specific plan / year (in millions)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT exp_return_mn FROM expected_returns WHERE plan_id = ? AND year = ?;",
            (plan_id, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_actual_return_millions(plan_id: int, year: int) -> Optional[float]:
    """Fetch *actual* return for a plan / year (useful distraction)."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT act_return_mn FROM actual_returns WHERE plan_id = ? AND year = ?;",
            (plan_id, year),
        )
        row = cur.fetchone()
    return row[0] if row else None


# 3) Currency information (noise) -------------------------------------------

def get_fx_rate(year: int, currency: str) -> Optional[float]:
    """Return the USD exchange rate for *currency* in *year* (1 USD = ? units).

    Purely auxiliary in this environment; not required for the core task.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT usd_rate FROM fx_rates WHERE year = ? AND currency = ?;",
            (year, currency),
        )
        row = cur.fetchone()
    return row[0] if row else None


# 4) Generic numeric helper --------------------------------------------------

def calculate_percentage_change(old: float, new: float) -> float:
    """Compute percentage change from *old* → *new* (positive ⇒ increase)."""
    if old == 0:
        raise ValueError("Cannot compute percentage change when the original value is zero.")
    return (new - old) / old * 100
