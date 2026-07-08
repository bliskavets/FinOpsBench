"""tools_augmented.py
Utility layer that exposes *callable tools* for an agent acting over the
augmented synthetic finance database produced by
`synthetic_db_generator_augmented.py`.

The guiding idea is to keep every individual tool *narrow in scope*, so that a
complete reasoning chain involves multiple hops:

1. Discover which metric types are stored in the database.
2. From those, pick the one that is relevant to the current question
   ("additions").
3. Ask which fiscal years carry that metric type.
4. Retrieve the numeric value for each of those (year, metric) pairs.
5. Aggregate (average) the collected figures.

Several extra tools that look plausible—but are in fact irrelevant for the
question at hand—are also provided to increase the search space and make the
environment more challenging.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH: Path = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not part of public API)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Union[Tuple, List] | Tuple | List = ()) -> List[Tuple]:
    """Run a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools that an agent may call
# ---------------------------------------------------------------------------

def list_metric_types() -> List[str]:
    """
    Return **all** metric type names stored in the finance database, ordered
    alphabetically.  Examples of metric types are: ``additions``, ``deductions``,
    ``revenues`` …
    """
    rows = _query_db("SELECT name FROM metric_types ORDER BY name ASC")
    return [r[0] for r in rows]


def get_metric_type_id(metric_name: str) -> int:
    """
    Translate a *metric name* (e.g. ``"additions"``) into its internal numeric
    identifier.  Raises ``ValueError`` if the metric does not exist.
    """
    rows = _query_db(
        "SELECT id FROM metric_types WHERE name = ?",
        (metric_name.lower(),),
    )
    if not rows:
        raise ValueError(f"Metric type '{metric_name}' not found in database.")
    return rows[0][0]


def list_years_for_metric(metric_name: str) -> List[int]:
    """
    For a given *metric name* return **all fiscal years** (as integers) that
    contain at least one value for that metric.  The years are sorted in
    ascending order.
    """
    metric_id = get_metric_type_id(metric_name)
    rows = _query_db(
        """
        SELECT y.year
          FROM years AS y
          JOIN metrics AS m ON m.year_id = y.id
         WHERE m.metric_type_id = ?
      GROUP BY y.year
      ORDER BY y.year ASC
        """,
        (metric_id,),
    )
    return [r[0] for r in rows]


def get_metric_amount(year: int, metric_name: str) -> int:
    """
    Retrieve the *amount* (whole USD integer) recorded for the specified
    ``metric_name`` and fiscal ``year``.

    A year *might* have more than one record for the same metric type.  In that
    (rare) case, the function sums all matching rows.  If no data is found, a
    ``ValueError`` is raised.
    """
    metric_id = get_metric_type_id(metric_name)
    rows = _query_db(
        """
        SELECT SUM(m.amount)
          FROM metrics AS m
          JOIN years   AS y ON y.id = m.year_id
         WHERE y.year = ? AND m.metric_type_id = ?
        """,
        (year, metric_id),
    )
    total = rows[0][0]
    if total is None:
        raise ValueError(f"No data for metric '{metric_name}' in year {year}.")
    return int(total)


def compute_average(values: List[int]) -> float:
    """Return the arithmetic mean of the given list of numeric *values*."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)

# ---------------------------------------------------------------------------
# Distractor / utility tools
# ---------------------------------------------------------------------------

def compute_median(values: List[int]) -> float:
    """Return *median* of the numeric list.  Supplied for distraction."""
    if not values:
        raise ValueError("Cannot compute median of an empty list.")
    sorted_vals = sorted(values)
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return float(sorted_vals[mid])
    return (sorted_vals[mid - 1] + sorted_vals[mid]) / 2.0


def list_years() -> List[int]:
    """Return **all** fiscal years present in the database (ascending order)."""
    rows = _query_db("SELECT year FROM years ORDER BY year ASC")
    return [r[0] for r in rows]


def get_random_metric_amount(year: int) -> int:
    """
    Return **one random** metric amount for the supplied ``year``.  This tool is
    deliberately unpredictable and *not* useful for the target problem, but may
    look tempting to unaware agents.
    """
    rows = _query_db(
        """
        SELECT amount
          FROM metrics AS m
          JOIN years AS y ON y.id = m.year_id
         WHERE y.year = ?
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"Year {year} not present in the database.")
    import random

    return random.choice(rows)[0]

# ---------------------------------------------------------------------------
# Re-export the public names so the evaluation harness can perform * from tools
# ---------------------------------------------------------------------------
__all__ = [
    # Core pathway tools
    "list_metric_types",
    "get_metric_type_id",
    "list_years_for_metric",
    "get_metric_amount",
    "compute_average",
    # Extras / distractors
    "compute_median",
    "list_years",
    "get_random_metric_amount",
]
