"""tools_augmented.py

A richer, more granular tool-kit that sits on top of the *augmented* synthetic
finance database created by `synthetic_db_generator_augmented.py`.  The design
purposely encourages multi–hop reasoning: the agent normally needs to resolve a
human-facing alias (e.g., "DSO") ➜ internal *metric_id* ➜ numeric values ➜
derived calculations.

Only high-level, well-documented callables are exported.  All low-level SQL
plumbing is hidden from the agent.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Union

__all__ = [
    # Core, solution-critical tools
    "resolve_metric_alias",
    "get_metric_value",
    "calculate_percentage_change",
    
    # Supplementary / distractor tools
    "list_metrics_by_category",
    "get_commentary_for_year",
]

_DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Open the SQLite database in read-only mode."""
    # URI mode ensures we never accidentally create a new DB when the expected
    # one is missing.
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


def _fetch_one(query: str, params: Tuple) -> Tuple:
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in synthetic_finance.db")
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools (exported)
# ---------------------------------------------------------------------------

# 1️⃣  Alias resolution -------------------------------------------------------

def resolve_metric_alias(alias: str) -> Dict[str, Union[int, str]]:
    """Resolve *alias* (case-insensitive) to its canonical metric.

    Returns a mapping: {"metric_id": int, "official_name": str}

    Example
    -------
    >>> resolve_metric_alias("DSO")
    {"metric_id": 1, "official_name": "Days of Sales Outstanding"}
    """
    # Try alias table first
    row = _fetch_one(
        """
        SELECT m.id, m.official_name
          FROM metric_aliases a
               JOIN metrics m ON m.id = a.metric_id
         WHERE lower(a.alias) = lower(?)
        """,
        (alias,),
    )
    metric_id, official_name = row
    return {"metric_id": int(metric_id), "official_name": str(official_name)}


# 2️⃣  Primitive value extraction -------------------------------------------

def get_metric_value(metric_id: int, fiscal_year: int) -> float:
    """Return the numeric *value* for (*metric_id*, *fiscal_year*).

    Example
    -------
    >>> metric_info = resolve_metric_alias("DSO")
    >>> get_metric_value(metric_info["metric_id"], 2015)
    48.0
    """
    row = _fetch_one(
        """
        SELECT value
          FROM metric_values
         WHERE metric_id = ? AND fiscal_year = ?
        """,
        (metric_id, fiscal_year),
    )
    (value,) = row
    return float(value)


# 3️⃣  Derived / utility computation ----------------------------------------

def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float], decimals: int = 1) -> str:
    """Return the percent change from *old_value* → *new_value* rounded & formatted.

    The result includes the percent sign, e.g. "14.3%".
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    pct = (float(new_value) - float(old_value)) / float(old_value) * 100.0
    return f"{round(pct, decimals)}%"

# ---------------------------------------------------------------------------
#  🔹 Supplemental / distractor tools  🔹
# ---------------------------------------------------------------------------

def list_metrics_by_category(category: str) -> List[str]:
    """Return all official metric names that belong to *category* (case-insensitive)."""
    rows = _fetch_all(
        """SELECT official_name FROM metrics WHERE lower(category) = lower(?)""",
        (category,),
    )
    return [name for (name,) in rows]


def get_commentary_for_year(metric_alias: str, fiscal_year: int) -> str:
    """Fetch stored analyst commentary for (*metric_alias*, *fiscal_year*).

    Note: commentary exists for **some** combinations only and is not necessary
    to solve the main task (it acts as a potential distraction).
    """
    # Resolve alias ➜ id first (reuse existing tool, not private helper).
    info = resolve_metric_alias(metric_alias)
    metric_id = info["metric_id"]
    row = _fetch_one(
        """
        SELECT analyst_note
          FROM commentary
         WHERE metric_id = ? AND fiscal_year = ?
        """,
        (metric_id, fiscal_year),
    )
    (note,) = row
    return note
