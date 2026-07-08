"""
Step 6 – tools_augmented.py
===========================
A richer – and deliberately more fragmented – tool set built on top of the
augmented SQLite database produced by *synthetic_db_generator_augmented.py*.

Design choices
--------------
•  There is **no single tool** that can directly answer the question.  An agent
   must combine *at least* three calls:
       1. translate a year into an internal *year_id*.
       2. translate the human-readable metric name ("diluted") into a
          *metric_type_id*.
       3. look-up the metric value with those two ids.
       4. repeat for the second year.
       5. calculate the arithmetic change.

•  Several plausible but irrelevant tools are exposed to increase surface area
   and the temptation to go down a wrong path.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Tuple

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT part of tool registry)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Have you executed the augmented "
            "database generator?"
        )
    return sqlite3.connect(DB_PATH)


def _fetch_one(query: str, params: Tuple[Any, ...]):
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for given parameters.")
        return row[0]


def _fetch_all(query: str, params: Tuple[Any, ...] = ()):  # helper for lists
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years for which *any* share metric exists."""
    rows = _fetch_all("SELECT year FROM years ORDER BY year ASC;")
    return [r[0] for r in rows]


def year_to_internal_id(year: int) -> int:
    """Translate a calendar year (e.g. 2006) into its internal *year_id*."""
    return int(_fetch_one("SELECT id FROM years WHERE year = ?;", (year,)))


def list_metric_types() -> List[str]:
    """Return all metric names available in the database (e.g. "basic", "diluted")."""
    rows = _fetch_all("SELECT name FROM metric_types ORDER BY name ASC;")
    return [r[0] for r in rows]


def metric_name_to_id(metric_name: str) -> int:
    """Translate a metric name into its *metric_type_id*.  Raises if unknown."""
    return int(_fetch_one("SELECT id FROM metric_types WHERE name = ?;", (metric_name,)))


def get_share_metric_by_ids(year_id: int, metric_type_id: int) -> float:
    """Return the *value* from share_metrics for the (year_id, metric_type_id) key."""
    return float(
        _fetch_one(
            """
            SELECT value FROM share_metrics
            WHERE year_id = ? AND metric_type_id = ?;
            """,
            (year_id, metric_type_id),
        )
    )


def compute_change(start_value: float, end_value: float) -> float:
    """Return *end_value – start_value*, rounded to one decimal place."""
    return round(end_value - start_value, 1)

# ---------------------------------------------------------------------------
# Irrelevant / Distractor tools (may lead agents astray)
# ---------------------------------------------------------------------------

def get_stock_options_granted(year: int) -> float:
    """Return the number of stock-option shares granted in a given year (millions).
    This information is *not* needed for the target question – it is provided
    solely to increase the search space.
    """
    year_id = year_to_internal_id(year)
    return float(
        _fetch_one(
            "SELECT granted FROM stock_option_activity WHERE year_id = ?;", (year_id,)
        )
    )


def get_treasury_shares_repurchased(year: int) -> float:
    """Return treasury shares repurchased in a year (millions). Irrelevant noise."""
    year_id = year_to_internal_id(year)
    return float(
        _fetch_one(
            "SELECT shares FROM treasury_share_repurchases WHERE year_id = ?;", (year_id,)
        )
    )

# ---------------------------------------------------------------------------
# Registry expected by smol-agents (or other orchestrators)
# ---------------------------------------------------------------------------

TOOLS: Dict[str, Any] = {
    # Core, useful for the correct plan
    "list_available_years": list_available_years,
    "year_to_internal_id": year_to_internal_id,
    "list_metric_types": list_metric_types,
    "metric_name_to_id": metric_name_to_id,
    "get_share_metric_by_ids": get_share_metric_by_ids,
    "compute_change": compute_change,
    # Distractions
    "get_stock_options_granted": get_stock_options_granted,
    "get_treasury_shares_repurchased": get_treasury_shares_repurchased,
}
