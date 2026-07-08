"""tools_augmented.py
--------------------------------------------------
High-level helper functions ("tools") that sit on top of the *augmented* 
synthetic_finance.db produced by synthetic_db_generator_augmented.py.  These
abstractions purposely hide the raw SQL schema from a language-model agent and
encourage step-by-step tool use.

All public functions *must* be pure (no hidden I/O side-effects) and should be
simple enough that the ground-truth solution can be expressed as a sequence of
calls.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict

# ---------------------------------------------------------------------------
# Constants / internal helpers
# ---------------------------------------------------------------------------

DB_PATH: str = "synthetic_finance.db"  # default path used by the generators


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Lightweight wrapper around SQLite SELECTs (read-only)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public Tools – the API that an agent can call
# ---------------------------------------------------------------------------

# 1) Introspection helpers ---------------------------------------------------

def list_all_entities(entity_type: str | None = None) -> List[str]:
    """
    Return a list of every entity name in the database.  The optional
    ``entity_type`` argument can be set to either "company" or "index" to
    filter the result.
    """
    if entity_type is None:
        rows = _run_query("SELECT name FROM entities ORDER BY name;")
    else:
        rows = _run_query(
            "SELECT name FROM entities WHERE type = ? ORDER BY name;", (entity_type,)
        )
    return [r[0] for r in rows]


def get_entity_type(entity_name: str) -> str:
    """Return the type ("company" or "index") for a given entity name."""
    rows = _run_query("SELECT type FROM entities WHERE name = ?;", (entity_name,))
    if not rows:
        raise ValueError(f"Entity '{entity_name}' not found.")
    return rows[0][0]

# 2) Calendar utilities ------------------------------------------------------

def get_latest_date() -> str:
    """Return the most recent calendar date that exists in the dates table."""
    rows = _run_query("SELECT MAX(iso_date) FROM dates;")
    return rows[0][0]


def get_latest_trading_date_for_year(year: int) -> str:
    """
    Fetch the latest *trading* day (trading_day = 1) that occurred in the given
    calendar year.  Example: year=2015 returns "2015-12-31".
    """
    rows = _run_query(
        """
        SELECT MAX(iso_date)
          FROM dates
         WHERE year = ? AND trading_day = 1;
        """,
        (year,),
    )
    return rows[0][0]

# 3) Cumulative-return series helpers ---------------------------------------

def get_cumulative_return(entity_name: str, iso_date: str) -> float:
    """
    Return the cumulative-return *index* value for a given entity on a specific
    date.  Raises if no record exists.
    """
    rows = _run_query(
        """
        SELECT cr.value
          FROM cumulative_returns cr
          JOIN entities e ON e.id = cr.entity_id
          JOIN dates d    ON d.id = cr.date_id
         WHERE e.name = ?
           AND d.iso_date = ?;
        """,
        (entity_name, iso_date),
    )
    if not rows:
        raise ValueError(
            f"No cumulative-return value for '{entity_name}' on '{iso_date}'."
        )
    return float(rows[0][0])


def get_latest_cumulative_return(entity_name: str) -> Dict[str, float | str]:
    """
    Convenience wrapper that returns *both* the latest observation date and the
    corresponding cumulative-return value for the requested entity.

    Returns a dict with keys: {"date": <iso_date>, "value": <float>}.
    """
    rows = _run_query(
        """
        SELECT d.iso_date, cr.value
          FROM cumulative_returns cr
          JOIN entities e ON e.id = cr.entity_id
          JOIN dates d    ON d.id = cr.date_id
         WHERE e.name = ?
         ORDER BY d.iso_date DESC
         LIMIT 1;
        """,
        (entity_name,),
    )
    if not rows:
        raise ValueError(f"No cumulative-return history for entity '{entity_name}'.")
    iso_date, val = rows[0]
    return {"date": iso_date, "value": float(val)}

# 4) Tiny arithmetic helpers -------------------------------------------------

def subtract(a: float, b: float) -> float:
    """Return the result of a - b (kept as float)."""
    return a - b


def to_percentage_string(value: float) -> str:
    """Convert a numeric value to an integer percentage string, e.g. 48 → "48%"."""
    return f"{round(value)}%"