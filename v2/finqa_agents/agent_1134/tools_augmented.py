"""tools_augmented.py
A richer collection of purpose-built tools that wrap the **augmented** SQLite
schema produced by `synthetic_db_generator_augmented.py`.

Only high-level, business-oriented helpers are exposed – *never* raw SQL access –
so that an LLM agent must stitch together several calls (multi-hop reasoning) to
obtain the final solution.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Tuple

_DB_PATH: str = "synthetic_finance.db"  # default location; generator writes here

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def _get_conn() -> sqlite3.Connection:
    """Return a cached SQLite connection to avoid opening multiple handles."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row  # nicer column access by name
    return conn


# ---------------------------------------------------------------------------
# TOOL 1 – company lookup
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:
    """Return the *company_id* for a given `company_name`.

    Parameters
    ----------
    company_name : str
        The exact name of the company as stored in the DB, e.g. "TargetCorp".

    Returns
    -------
    int
        The surrogate key `company_id`.
    """
    cur = _get_conn().cursor()
    cur.execute("SELECT company_id FROM companies WHERE company_name = ?", (company_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company '{company_name}' not found in database")
    return int(row["company_id"])


# ---------------------------------------------------------------------------
# TOOL 2 – metric lookup
# ---------------------------------------------------------------------------

def get_metric_id(metric_name: str) -> int:
    """Return the *metric_id* given a human-readable `metric_name`.

    Example metric names include:
      • "Gross Margin Percentage"
      • "Net Sales"
      • "Operating Income"
    """
    cur = _get_conn().cursor()
    cur.execute("SELECT metric_id FROM metrics WHERE metric_name = ?", (metric_name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not registered in DB")
    return int(row["metric_id"])


# ---------------------------------------------------------------------------
# TOOL 3 – fetch a single metric value (id-based)
# ---------------------------------------------------------------------------

def get_metric_value(company_id: int, year: int, metric_id: int) -> float:
    """Return the *value* of a specific metric for a given company & year.

    This low-level accessor forces an agent to decompose the task: first obtain
    `company_id`, then `metric_id`, and finally the numeric value.
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT value
          FROM financial_data
         WHERE company_id = ? AND year = ? AND metric_id = ?
        """,
        (company_id, year, metric_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for company_id={company_id}, year={year}, metric_id={metric_id}"
        )
    return float(row["value"])


# ---------------------------------------------------------------------------
# TOOL 4 – convenience wrapper (name-based)
# ---------------------------------------------------------------------------

def get_metric_value_by_name(company_name: str, year: int, metric_name: str) -> float:
    """Return a metric value using *names* instead of surrogate keys.

    Internally combines TOOL 1, TOOL 2, and TOOL 3, but remains useful for
    agents that prefer a single hop for the lookup.  Arithmetic must still be
    performed separately.
    """
    cid = get_company_id(company_name)
    mid = get_metric_id(metric_name)
    return get_metric_value(cid, year, mid)


# ---------------------------------------------------------------------------
# TOOL 5 – arithmetic helper
# ---------------------------------------------------------------------------

def calculate_difference(later_value: float, earlier_value: float) -> float:
    """Compute the *change* between two numeric values (rounded to 1 decimal).

    A standalone arithmetic tool intentionally separates data retrieval from
    reasoning so that an agent must assemble a multi-step plan.
    """
    diff = later_value - earlier_value
    return round(diff, 1)


# ---------------------------------------------------------------------------
# EXTRA (decoy) TOOLS – may distract naïve agents
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return all metric names present in the DB (decoy helper)."""
    cur = _get_conn().cursor()
    cur.execute("SELECT metric_name FROM metrics ORDER BY metric_name ASC")
    return [row[0] for row in cur.fetchall()]


def list_company_years(company_name: str) -> List[int]:
    """Return all years for which *any* data exists for the specified company."""
    cid = get_company_id(company_name)
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT DISTINCT year FROM financial_data WHERE company_id = ? ORDER BY year ASC",
        (cid,),
    )
    return [row[0] for row in cur.fetchall()]
