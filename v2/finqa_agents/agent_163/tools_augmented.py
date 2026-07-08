import os
import sqlite3
from typing import List, Tuple, Dict, Any, Union

"""
tools_augmented.py  (Step 6)
───────────────────────────────────────────────────────────────────────────────
This module exposes a *richer* set of tools that sit on top of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.

The target question can still be solved, but now requires **multiple hops**:
    1. Resolve the human-readable facility name → category_id
    2. Fetch the `approximate_size_sqft` metric for that category_id
    3. Repeat 1–2 for the second facility type
    4. Compute the ratio via `compute_ratio`

A handful of extra / irrelevant tools are provided to increase the possibility
of distraction for large language-model agents.
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ──────────────────────────────────────────────────────────────────────────────
# Internal helpers (NOT exposed to the agent)                                   
# ──────────────────────────────────────────────────────────────────────────────

def _query_single_value(sql: str, params: Tuple[Any, ...]) -> Any:
    """Run a SQL query expected to return exactly one row & one column."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no results.")
    return row[0]

# ──────────────────────────────────────────────────────────────────────────────
# Public tools exposed to the agent                                             
# ──────────────────────────────────────────────────────────────────────────────

def get_facility_category_id(facility_name: str) -> int:
    """Return the *category_id* corresponding to a human-readable facility name.

    Example:
        get_facility_category_id("warehouses")  ➜ 4
    """
    sql = "SELECT category_id FROM facility_categories WHERE LOWER(category_name) = LOWER(?);"
    return int(_query_single_value(sql, (facility_name.strip(),)))


def get_metric_value(category_id: int, metric_name: str) -> int:
    """Return the integer metric_value for the given category & metric name.

    Example:
        size = get_metric_value(4, "approximate_size_sqft")
    """
    sql = (
        "SELECT metric_value FROM facility_metrics "
        "WHERE category_id = ? AND metric_name = ?;"
    )
    return int(_query_single_value(sql, (category_id, metric_name)))


def compute_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Compute `numerator ÷ denominator` rounded to one decimal place."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return round(float(numerator) / float(denominator), 1)

# ──────────────────────────────────────────────────────────────────────────────
# Additional (distractor) helper tools                                          
# ──────────────────────────────────────────────────────────────────────────────

def list_all_categories() -> List[Tuple[int, str]]:
    """Return a list of (category_id, category_name) tuples for *all* facilities."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category_id, category_name FROM facility_categories ORDER BY category_id;")
    rows = cur.fetchall()
    conn.close()
    return [(int(cid), str(name)) for cid, name in rows]


def list_available_metric_names() -> List[str]:
    """Return a sorted list of *distinct* metric names present in the DB."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT metric_name FROM facility_metrics;")
    rows = cur.fetchall()
    conn.close()
    distinct = sorted({row[0] for row in rows})
    return distinct


def get_approximate_number(category_id: int) -> int:
    """Convenience wrapper – returns `approximate_number` for a given facility."""
    return get_metric_value(category_id, "approximate_number")