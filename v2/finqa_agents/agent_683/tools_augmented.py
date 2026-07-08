"""
Augmented Toolset for the Synthetic Finance Environment
======================================================
These functions constitute the ONLY interface that an autonomous agent
is allowed to use for retrieving information from the augmented
`synthetic_finance.db` database.  **No raw SQL is ever exposed.**  The
helper abstractions are intentionally granular so that an agent has to
invoke several tools (multi-hop reasoning) before it can compute the
final numeric answer required by the task.

Database recap (relevant tables)
--------------------------------
1. metrics(metric_id PK, name UNIQUE)
2. metric_values(value_id PK, metric_id FK, fiscal_year, amount)

Several other tables also exist (departments, quarterly_metric_values,
etc.) but they are *not* necessary for solving the current question.
They are purposefully ignored here so that the API surface remains
compact yet complete for the task at hand.
"""

import sqlite3
from typing import List, Optional, Tuple

_DB_PATH: str = "synthetic_finance.db"

###############################################################################
# Internal helper (not exposed to the agent)                                  #
###############################################################################

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SELECT query against the local SQLite DB and return rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tool functions                                                       #
###############################################################################

def search_metrics_by_keyword(keyword: str) -> List[str]:
    """Return metric names that *contain* the given keyword (case-insensitive).

    Example:  search_metrics_by_keyword("unrealized") →
              ["change in unrealized gains on derivative instruments", ...]
    """
    rows = _run_query(
        "SELECT name FROM metrics WHERE lower(name) LIKE '%' || lower(?) || '%' ORDER BY name;",
        (keyword,),
    )
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> Optional[int]:
    """Resolve a human-readable *metric_name* to its internal metric_id."""
    rows = _run_query("SELECT metric_id FROM metrics WHERE name = ?;", (metric_name,))
    return rows[0][0] if rows else None


def list_years_for_metric_id(metric_id: int) -> List[int]:
    """Return all fiscal years for which *any* values exist for the metric_id."""
    rows = _run_query(
        "SELECT DISTINCT fiscal_year FROM metric_values WHERE metric_id = ? ORDER BY fiscal_year;",
        (metric_id,),
    )
    return [r[0] for r in rows]


def get_metric_amount_by_id(metric_id: int, year: int) -> Optional[int]:
    """Get the stored *amount* (in whole millions) for a metric in a given year."""
    rows = _run_query(
        """
        SELECT amount FROM metric_values
        WHERE metric_id = ? AND fiscal_year = ?
        """,
        (metric_id, year),
    )
    return rows[0][0] if rows else None


def compute_absolute_difference(a: int, b: int) -> int:
    """Return |a − b| as an integer."""
    return abs(a - b)

# --------------------------------------------------------------------------- #
# Distractor / convenience utilities (do NOT contribute to the final answer) #
# --------------------------------------------------------------------------- #

def list_all_metric_names() -> List[str]:
    """Return every metric name in alphabetical order (potentially large)."""
    rows = _run_query("SELECT name FROM metrics ORDER BY name;")
    return [r[0] for r in rows]


def list_top_n_metrics(n: int = 5) -> List[str]:
    """Return the first *n* metric names alphabetically. Purely decorative."""
    rows = _run_query("SELECT name FROM metrics ORDER BY name LIMIT ?;", (n,))
    return [r[0] for r in rows]

###############################################################################
# Specify what is exportable for `from tools_augmented import *`               #
###############################################################################

__all__ = [
    "search_metrics_by_keyword",
    "get_metric_id",
    "list_years_for_metric_id",
    "get_metric_amount_by_id",
    "compute_absolute_difference",
    # Distractors / extras
    "list_all_metric_names",
    "list_top_n_metrics",
]