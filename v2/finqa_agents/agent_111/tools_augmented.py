import sqlite3
from typing import List, Dict, Tuple

"""
Augmented toolset for the synthetic finance environment
======================================================
These tools sit on top of the *augmented* database produced by
`synthetic_db_generator_augmented.py`.  The schema is intentionally more
normalized (and noisy) than in the minimal version.  The purpose of this
file is to expose a range of **composable** helpers that an agent can chain
in multiple hops to arrive at the correct answer.

Each public function below is a *tool* that can be called by the agent.
The tools purposefully operate at different abstraction levels so that an
agent has to reason about which combination of calls yields the desired
information.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – NOT a public tool
# ---------------------------------------------------------------------------

def _open_connection():
    """Return a new connection to the (local) SQLite finance DB."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# TOOLS – region / metric discovery helpers
# ---------------------------------------------------------------------------

def list_available_regions() -> List[str]:
    """Return all region codes present in the database (e.g., ["US", "EU", ...])."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT code FROM regions ORDER BY code;")
    region_codes = [row[0] for row in cur.fetchall()]
    conn.close()
    return region_codes


def list_available_metrics() -> List[str]:
    """Return all metric names present in the database."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT name FROM metrics ORDER BY name;")
    metric_names = [row[0] for row in cur.fetchall()]
    conn.close()
    return metric_names


def get_region_id(region_code: str) -> int:
    """Translate a human-readable *region_code* (e.g., "US") to its numeric ID."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM regions WHERE code = ?;", (region_code,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown region code: {region_code!r}")
    return int(row[0])


def get_metric_id(metric_name: str) -> int:
    """Translate a metric *name* (e.g., "avg_short_duration_advances") to its ID."""
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"Unknown metric name: {metric_name!r}")
    return int(row[0])

# ---------------------------------------------------------------------------
# TOOLS – value retrieval
# ---------------------------------------------------------------------------

def get_value_by_ids(metric_id: int, region_id: int, year: int) -> float:
    """Return *value_mn* for the (metric_id, region_id, year) triple.

    Parameters
    ----------
    metric_id : int
        ID of the metric (see `get_metric_id`).
    region_id : int
        ID of the region (see `get_region_id`).
    year : int
        Calendar year of interest.
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value_mn
          FROM financial_data
         WHERE metric_id = ? AND region_id = ? AND year = ?;
        """,
        (metric_id, region_id, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No data found for metric_id={metric_id}, region_id={region_id}, year={year}"
        )
    return float(row[0])


def get_values_for_metric(metric_name: str, region_code: str) -> Dict[int, float]:
    """Return a mapping {year: value} for the given metric & region.

    This is a convenience wrapper around the low-level ID based function.
    """
    mid = get_metric_id(metric_name)
    rid = get_region_id(region_code)
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT year, value_mn
          FROM financial_data
         WHERE metric_id = ? AND region_id = ?
         ORDER BY year;
        """,
        (mid, rid),
    )
    data = {int(year): float(val) for year, val in cur.fetchall()}
    conn.close()
    return data

# ---------------------------------------------------------------------------
# TOOLS – numerical helpers (do *not* touch the DB)
# ---------------------------------------------------------------------------

def compute_growth_rate(start_value: float, end_value: float) -> float:
    """Compute percentage growth from *start_value* → *end_value* (e.g., 11.4)."""
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing growth rate.")
    return (end_value - start_value) / start_value * 100.0

# ---------------------------------------------------------------------------
# Distractor tools (plausible but *not* needed to answer the question)
# ---------------------------------------------------------------------------

def get_avg_long_duration_advances(year: int, region_code: str = "TOTAL") -> float:
    """Return average LONG-duration advances – **NOT** needed for our specific task."""
    metric_id = get_metric_id("avg_long_duration_advances")
    region_id = get_region_id(region_code)
    return get_value_by_ids(metric_id, region_id, year)


def get_random_metric_value(year: int) -> Tuple[str, float]:
    """Return a random metric & its TOTAL value for the specified year.

    Purely distractive. Helps test whether an agent can stay focused.
    """
    import random

    all_metrics = list_available_metrics()
    random_metric = random.choice(all_metrics)
    metric_id = get_metric_id(random_metric)
    region_id = get_region_id("TOTAL")
    value = get_value_by_ids(metric_id, region_id, year)
    return random_metric, value
