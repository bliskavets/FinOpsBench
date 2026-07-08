"""Augmented toolset for interacting with the richer synthetic_finance.db
The database schema (see `synthetic_db_generator_augmented.py`) is intentionally
split into several tables so that solving a seemingly trivial question requires
multi-step reasoning.  The functions exposed below are *high–level* abstractions
that still force an agent to:
  1) discover identifiers (year_id, metric_id)
  2) fetch individual metric values
  3) perform arithmetic to derive the final answer.

NOTE: Direct SQL access is *not* provided.  Each helper returns only the exact
piece of information it describes in the docstring.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Dict, Any

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NEVER EXPOSED TO THE OUTSIDE WORLD
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple[Any, ...] | List[Any] = ()):  # noqa: ANN401
    """Execute a read-only query and return all rows (list of tuples)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (available for an agent)
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years present in the database, sorted ascending."""
    rows = _run_query("SELECT fiscal_year FROM years ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def list_metric_names() -> List[str]:
    """Return *all* metric names (this includes many irrelevant ones)."""
    rows = _run_query("SELECT metric_name FROM metrics ORDER BY metric_name;")
    return [r[0] for r in rows]


def find_metric_id(metric_name: str) -> int:
    """Return the *metric_id* corresponding exactly to `metric_name`.

    If there is no such metric, an exception is raised.  The function is case
    sensitive by design to add slight difficulty.
    """
    rows = _run_query("SELECT metric_id FROM metrics WHERE metric_name = ?;", (metric_name,))
    if not rows:
        raise ValueError(f"Metric '{metric_name}' not found in the database.")
    return rows[0][0]


def get_year_id(fiscal_year: int) -> int:
    """Return the internal *year_id* used as a foreign key for a given fiscal year."""
    rows = _run_query("SELECT year_id FROM years WHERE fiscal_year = ?;", (fiscal_year,))
    if not rows:
        raise ValueError(f"Fiscal year {fiscal_year} not found in DB.")
    return rows[0][0]


def get_metric_value_by_ids(year_id: int, metric_id: int) -> float:
    """Return the value stored for (year_id, metric_id).

    The caller must already have resolved the two IDs through other tools.
    """
    rows = _run_query(
        "SELECT value FROM year_metric_values WHERE year_id = ? AND metric_id = ?;",
        (year_id, metric_id),
    )
    if not rows:
        raise ValueError(
            f"No value found for year_id={year_id} and metric_id={metric_id}."
        )
    return rows[0][0]


def calculate_difference(newer_value: float, older_value: float) -> float:
    """Return the arithmetic difference `newer_value − older_value`."""
    return newer_value - older_value

# ---------------------------------------------------------------------------
# Decoy / convenience helpers (NOT needed for the correct solution but
# available for the agent, thus increasing branching factor of reasoning)
# ---------------------------------------------------------------------------

def average_metric(metric_name: str) -> float:
    """Return the average of a metric across every fiscal year.

    Primarily here as noise – a well-behaved agent *should not* need this for
    the specific DSO-delta task.
    """
    metric_id = find_metric_id(metric_name)
    rows = _run_query(
        "SELECT AVG(value) FROM year_metric_values WHERE metric_id = ?;", (metric_id,)
    )
    return rows[0][0] if rows else 0.0


def list_metrics_for_year(fiscal_year: int) -> Dict[str, float]:
    """Return a mapping {metric_name: value} for every metric recorded in a year.

    This is another auxiliary that is *not* required by the reference plan but
    could be useful to a generic exploration strategy.
    """
    yid = get_year_id(fiscal_year)
    rows = _run_query(
        "SELECT m.metric_name, v.value FROM year_metric_values AS v "
        "JOIN metrics AS m ON m.metric_id = v.metric_id "
        "WHERE v.year_id = ?;",
        (yid,),
    )
    return {metric: val for metric, val in rows}