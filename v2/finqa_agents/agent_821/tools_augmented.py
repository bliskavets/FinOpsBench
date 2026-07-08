"""tools_augmented.py – Toolset for the augmented synthetic finance database

Every public function in this file is intended to be exposed to the language
model as a tool.  No raw SQL‐like capability is given; instead an abstraction
layer enforces multi-hop retrieval by splitting the task across small helper
functions.

The *canonical* route to answer the evaluation question is the following
sequence (at minimum four hops):

1. resolve_metric_alias() – map an alias such as "income_tax_benefit_realized"
   to its canonical human-readable form ("income tax benefit realized").
2. get_metric_id() – convert the canonical name to the internal metric_id
   used by the database.
3. list_years_for_metric() – enumerate all fiscal years that contain a value
   for the metric_id obtained in the previous step.
4. get_metric_value() – fetch the numeric value for every year discovered.
5. compute_average() – (optional convenience) compute the arithmetic mean of
   the collected values.

Numerous decoy helpers are also present to enlarge the search space; the agent
is not forced to call every single one of them.
"""

from __future__ import annotations

import os
import sqlite3
from statistics import mean
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    if not os.path.isfile(_DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{_DB_PATH}'. Did you forget to "
            "run synthetic_db_generator_augmented.py?"
        )
    return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Public tools – these will be registered with the agent framework
# ---------------------------------------------------------------------------

def resolve_metric_alias(alias: str) -> str:
    """Return the canonical metric name for a provided alias.

    If the alias is already a canonical name, it is returned unchanged.  If the
    alias cannot be resolved, a ValueError is raised.
    """
    alias = alias.strip().lower()
    conn = _get_connection()
    cur = conn.cursor()

    # 1) Check direct hit in canonical metric names
    cur.execute("SELECT name FROM metrics WHERE LOWER(name) = ?", (alias,))
    row = cur.fetchone()
    if row:
        conn.close()
        return row[0]

    # 2) Indirection via metric_aliases table
    cur.execute(
        """
        SELECT m.name
          FROM metric_aliases a
          JOIN metrics m ON m.id = a.metric_id
         WHERE LOWER(a.alias) = ?
        """,
        (alias,),
    )
    row = cur.fetchone()
    conn.close()

    if row:
        return row[0]

    raise ValueError(f"Alias '{alias}' could not be resolved to a metric name.")


def get_metric_id(metric_name: str) -> int:
    """Return internal numeric id for the provided canonical metric name."""
    canonical = metric_name.strip().lower()
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM metrics WHERE LOWER(name) = ?", (canonical,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not present in database.")
    return int(row[0])


def list_metrics() -> List[str]:
    """List the names of all canonical metrics stored in the database."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name ASC")
    metrics = [r[0] for r in cur.fetchall()]
    conn.close()
    return metrics


def list_years_for_metric(metric_id: int) -> List[int]:
    """Return a sorted list of fiscal years that contain a value for metric_id."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT y.year
          FROM metric_values v
          JOIN years y ON y.id = v.year_id
         WHERE v.metric_id = ?
         ORDER BY y.year ASC;
        """,
        (metric_id,),
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years


def get_metric_value(year: int, metric_id: int) -> float:
    """Fetch the numeric value for a given metric_id and fiscal year."""
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT v.value
          FROM metric_values v
          JOIN years y ON y.id = v.year_id
         WHERE y.year = ? AND v.metric_id = ?;
        """,
        (year, metric_id),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No entry for metric_id={metric_id} in fiscal year {year}.")
    return float(row[0])


def get_random_metric_value(year: int) -> Tuple[str, float]:
    """Return the name and value of a randomly chosen decoy metric for a year.

    This is a *distractor* tool – not useful for solving the evaluation task
    but available to increase the branching factor.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT m.name, v.value
          FROM metric_values v
          JOIN years y ON y.id = v.year_id
          JOIN metrics m ON m.id = v.metric_id
         WHERE y.year = ?
         ORDER BY RANDOM() LIMIT 1;
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Year not present in database or has no metrics.")
    return row[0], float(row[1])


def compute_average(values: List[float]) -> float:
    """Return arithmetic mean of provided list (wrapper around statistics.mean)."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return float(mean(values))

# ---------------------------------------------------------------------------
# End of public tools
# ---------------------------------------------------------------------------