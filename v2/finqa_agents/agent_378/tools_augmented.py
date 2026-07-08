import sqlite3
from typing import List, Optional

"""
A richer toolset that interfaces with the *augmented* synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

Goals of this toolkit:
1. Expose the database only through *task-specific* abstractions (no raw SQL).
2. Split the information flow across several granular tools so that an agent
   must perform multi-hop reasoning to recover the final answer.
3. Add a handful of irrelevant helper tools that can potentially mislead
   poorly-designed agents.
"""

_DB_PATH = "synthetic_finance.db"  # single source of truth for DB location

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: tuple = ()) -> List[tuple]:
    """Execute a read-only query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return a sorted list of *metric names* recorded in the finance database.

    Example
    -------
    >>> list_available_metrics()
    ['coupon']
    """
    rows = _run_query("SELECT DISTINCT metric_name FROM metrics;")
    return sorted(r[0] for r in rows)


def get_metric_id(metric_name: str) -> int:
    """Return the primary-key *metric_id* for a given *metric_name*.

    Raises
    ------
    ValueError
        If the name does not exist in the `metrics` table.
    """
    rows = _run_query(
        "SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,)
    )
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in database.")
    return int(rows[0][0])


def get_metric_value_by_id(metric_id: int, year: int) -> float:
    """Return the numeric *value* for a given metric ID and calendar year.

    Parameters
    ----------
    metric_id : int
        Foreign-key into `metrics` table.
    year : int
        Calendar year (e.g. 2015).
    """
    rows = _run_query(
        "SELECT value FROM yearly_metric_values WHERE year = ? AND metric_id = ?;",
        (year, metric_id),
    )
    if not rows:
        raise ValueError(f"Value for metric_id={metric_id} in {year} not found.")
    return float(rows[0][0])


def get_rate_adjustment(year: int, adjustment_type: str) -> float:
    """Return the numerical *value* of a specific rate adjustment in a year.

    The adjustments table stores deltas (positive or negative) that are applied
    to the base coupon to derive other rates such as the *effective* borrowing
    rate after swaps.
    """
    rows = _run_query(
        "SELECT value FROM rate_adjustments WHERE year = ? AND adjustment_type = ?;",
        (year, adjustment_type),
    )
    if not rows:
        raise ValueError(
            f"Rate adjustment '{adjustment_type}' for {year} not present in DB."
        )
    return float(rows[0][0])


# ---------------------------------------------------------------------------
# Distractor / noise tools (not required for the correct answer)
# ---------------------------------------------------------------------------

def list_economic_series_for_year(year: int) -> List[str]:
    """Return the names of all economic series stored for *year* (pure noise)."""
    rows = _run_query(
        "SELECT DISTINCT series_name FROM unrelated_economic_data WHERE year = ?;",
        (year,),
    )
    return sorted(r[0] for r in rows)


def get_economic_figure(year: int, series_name: str) -> Optional[float]:
    """Return a random economic figure (irrelevant to the task)."""
    rows = _run_query(
        "SELECT figure FROM unrelated_economic_data WHERE year = ? AND series_name = ? LIMIT 1;",
        (year, series_name),
    )
    return None if not rows else float(rows[0][0])