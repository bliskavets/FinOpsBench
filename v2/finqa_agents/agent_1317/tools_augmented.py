"""tools_augmented.py
A richer collection of high-level helpers that an autonomous agent can employ
when reasoning over the augmented `synthetic_finance.db` created by
`synthetic_db_generator_augmented.py`.

The public interface purposely offers only business-semantic functions – the
underlying SQL is hidden away.  Several convenience tools are included that
*look* helpful but are in fact unnecessary for answering the target question;
this aims to increase the branching factor of the agent’s search space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default location written by the generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite DB (foreign keys enforced)."""
    conn = sqlite3.connect(DB_PATH, uri=False)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetchone(query: str, params: Tuple = ()) -> Optional[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()) -> List[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools available to an agent
# ---------------------------------------------------------------------------

def list_all_metrics() -> List[str]:
    """Return the full list of metric names available in the warehouse."""
    rows = _fetchall("SELECT metric_name FROM metrics_dim ORDER BY metric_name ASC;")
    return [r[0] for r in rows]


def search_metrics(keyword: str) -> List[str]:
    """Fuzzy-search metric names containing the supplied keyword (case-insensitive)."""
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT metric_name FROM metrics_dim
         WHERE LOWER(metric_name) LIKE ?
         ORDER BY metric_name;
        """,
        (pattern,),
    )
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Return the surrogate *metric_id* for a given metric name.

    Raises ValueError if the metric cannot be found.
    """
    row = _fetchone(
        "SELECT metric_id FROM metrics_dim WHERE metric_name = ?;",
        (metric_name,),
    )
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not present in database.")
    return int(row[0])


def get_available_dates(metric_name: str) -> List[str]:
    """List all snapshot dates recorded for the supplied metric name (ascending)."""
    mid = get_metric_id(metric_name)
    rows = _fetchall(
        """
        SELECT as_of_date FROM metric_values
         WHERE metric_id = ?
         ORDER BY as_of_date ASC;
        """,
        (mid,),
    )
    return [r[0] for r in rows]


def get_metric_value(metric_name: str, date: str) -> float:
    """Fetch the numeric amount (in thousands) for *metric_name* on *date*.

    Args:
        metric_name: Descriptive label exactly as stored in the DB.
        date:        ISO date string (YYYY-MM-DD).

    Raises:
        ValueError if no matching row exists.
    """
    mid = get_metric_id(metric_name)
    row = _fetchone(
        """
        SELECT value FROM metric_values
         WHERE metric_id = ? AND as_of_date = ?;
        """,
        (mid, date),
    )
    if row is None:
        raise ValueError(
            f"No entry for metric '{metric_name}' on '{date}'.")
    return float(row[0])


def get_latest_metric_value(metric_name: str) -> Tuple[str, float]:
    """Return the *most recent* (date, value) tuple for the provided metric."""
    mid = get_metric_id(metric_name)
    row = _fetchone(
        """
        SELECT as_of_date, value FROM metric_values
         WHERE metric_id = ?
         ORDER BY as_of_date DESC
         LIMIT 1;
        """,
        (mid,),
    )
    if row is None:
        raise ValueError(f"Metric '{metric_name}' has no stored values.")
    return (row[0], float(row[1]))

# ---------------------------------------------------------------------------
# Numeric helper utilities – these are side-effect-free, deterministic, and
# intentionally generic so that an agent might over-rely on them.
# ---------------------------------------------------------------------------

def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """Return (numerator/denominator)×100 rounded to *decimals* places as a string."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero while computing percentage.")
    pct = round((numerator / denominator) * 100, decimals)
    return f"{pct:.{decimals}f}%"


def compute_year_over_year_change(metric_name: str, start_date: str, end_date: str, decimals: int = 2) -> str:
    """Percentage change between two snapshots of the same metric (distractor)."""
    start_val = get_metric_value(metric_name, start_date)
    end_val = get_metric_value(metric_name, end_date)
    return calculate_percentage(end_val - start_val, abs(start_val), decimals)

# ---------------------------------------------------------------------------
# The module’s __all__ explicitly lists the public interface visible to the LM.
# ---------------------------------------------------------------------------

__all__ = [
    "list_all_metrics",
    "search_metrics",
    "get_metric_id",
    "get_available_dates",
    "get_metric_value",
    "get_latest_metric_value",
    "calculate_percentage",
    "compute_year_over_year_change",
]