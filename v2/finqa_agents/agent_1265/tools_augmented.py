"""tools_augmented.py
Extended tool-set that works with the *augmented* synthetic_finance.db produced
by synthetic_db_generator_augmented.py
--------------------------------------------------------------------------
The goal of this module is two-fold:
1. Expose JUST ENOUGH high-level helper functions so that an agent (or the
   reference solver in correct_plan_augmented.py) can recover the true answer
   through *multiple* tool invocations.
2. Provide several extra / decoy tools.  They behave correctly but are NOT
   required to solve the task, creating potential distractions for a naïve
   strategy.

IMPORTANT:  NONE of the functions exposes raw SQL or arbitrary table access.
They are coarse-grained abstractions that return small, well-typed Python
objects (dicts, lists, tuples, floats, …).
"""

from __future__ import annotations

import sqlite3
import random
from pathlib import Path
from typing import Dict, List, Tuple

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exported as tools)
###############################################################################

def _connect():
    """Return a fresh sqlite3 connection with row access by name."""
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _metric_id(code: str) -> int:
    """Translate a metric *code* (e.g. "state_local_after_federal") into the
    corresponding id from tax_metrics.
    Raises RuntimeError if the code is unknown.
    """
    query = "SELECT id FROM tax_metrics WHERE code = ?;"
    with _connect() as conn:
        row = conn.execute(query, (code,)).fetchone()
    if row is None:
        raise RuntimeError(f"Metric code not found: {code}")
    return int(row["id"])

###############################################################################
# CORE TOOLS (needed for the *real* solution)
###############################################################################

def get_years_for_metric(metric_code: str) -> List[int]:
    """Return a sorted list of *years* for which the given tax metric is
    present in the database.
    Example
    -------
    >>> get_years_for_metric("state_local_after_federal")
    [1999, 2000, 2001, 2002, 2003, 2004, 2005]
    """
    q = (
        "SELECT y.year FROM tax_data d "
        "JOIN years y   ON y.id = d.year_id "
        "WHERE d.metric_id = ? ORDER BY y.year;"
    )
    with _connect() as conn:
        rows = conn.execute(q, (_metric_id(metric_code),)).fetchall()
    return [int(r["year"]) for r in rows]


def get_state_local_percentage_by_year(year: int) -> float:
    """Return the *percentage value* for the metric
    "state and local income taxes after federal income tax effects" for the
    requested *year*.

    Raises
    ------
    KeyError – If that particular year does not have the metric.
    """
    code = "state_local_after_federal"
    q = (
        "SELECT d.value FROM tax_data d "
        "JOIN years y ON y.id = d.year_id "
        "WHERE y.year = ? AND d.metric_id = ?;"
    )
    with _connect() as conn:
        row = conn.execute(q, (year, _metric_id(code))).fetchone()
    if row is None:
        raise KeyError(f"No state/local tax data for year {year}.")
    return float(row["value"])


def get_active_healthcare_trend_change() -> Dict[str, float]:
    """Return the *active* health-care trend change record.

    Returns a dict with keys: old_rate, new_rate, effective_year.
    """
    q = (
        "SELECT old_rate, new_rate, effective_year FROM healthcare_trend_rates "
        "WHERE is_active = 1 LIMIT 1;"
    )
    with _connect() as conn:
        row = conn.execute(q).fetchone()
    if row is None:
        raise RuntimeError("No active healthcare trend change found.")
    return {
        "old_rate": float(row["old_rate"]),
        "new_rate": float(row["new_rate"]),
        "effective_year": int(row["effective_year"]),
    }


def compute_rate_delta(old_rate: float, new_rate: float) -> float:
    """Simple arithmetic helper that returns (new_rate - old_rate).
    Exposed as a *tool* to force an extra hop instead of doing arithmetic
    inline.
    """
    return new_rate - old_rate

###############################################################################
# DECOY / SUPPLEMENTARY TOOLS (not required for the answer)
###############################################################################

def list_tax_metric_codes() -> List[str]:
    """Return a list of ALL metric codes available in the DB.  Useful, but also
    a potential distraction because many of them are irrelevant.
    """
    with _connect() as conn:
        rows = conn.execute("SELECT code FROM tax_metrics ORDER BY code;").fetchall()
    return [r["code"] for r in rows]


def get_metric_description(code: str) -> str:
    """Return the human-readable description for a given metric code."""
    with _connect() as conn:
        row = conn.execute("SELECT description FROM tax_metrics WHERE code = ?;", (code,)).fetchone()
    if row is None:
        raise KeyError(f"Unknown metric code: {code}")
    return str(row["description"])


def get_inactive_healthcare_changes() -> List[Tuple[float, float, int]]:
    """Return a list of *inactive* (old_rate, new_rate, effective_year) tuples.
    Pure distraction; not useful to answer the main question.
    """
    q = (
        "SELECT old_rate, new_rate, effective_year FROM healthcare_trend_rates "
        "WHERE is_active = 0 ORDER BY effective_year;"
    )
    with _connect() as conn:
        rows = conn.execute(q).fetchall()
    return [(float(r["old_rate"]), float(r["new_rate"]), int(r["effective_year"])) for r in rows]


def get_random_factoid() -> str:
    """Return a random, irrelevant factoid from the random_factoids table."""
    with _connect() as conn:
        rows = conn.execute("SELECT fact FROM random_factoids;").fetchall()
    if not rows:
        return "No factoids available."
    return random.choice(rows)["fact"]
