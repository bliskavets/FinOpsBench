"""tools_augmented.py

A richer set of abstraction tools for the augmented synthetic finance database
(`synthetic_finance.db`).  The idea is to compel an LLM-based agent to perform
multiple reasoning hops (resolve IDs → pull data → compute derived value) while
also providing a few tempting, but ultimately irrelevant, helper functions that
could lead to dead-ends if chosen unwisely.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Constants & internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _conn() -> sqlite3.Connection:  # pragma: no cover
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {DB_PATH}. Did you run synthetic_db_generator_augmented.py?"
        )
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def _fetchone(query: str, params: tuple) -> sqlite3.Row:
    with _conn() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No row returned for the given parameters.")
    return row


# ---------------------------------------------------------------------------
# Core discovery tools (IDs ↔ names)
# ---------------------------------------------------------------------------

def list_plans() -> List[str]:
    """Return human-readable names of all benefit plans stored in the DB."""
    with _conn() as conn:
        return [r["name"] for r in conn.execute("SELECT name FROM plan ORDER BY plan_id")]


def get_plan_id_by_name(plan_name: str) -> int:
    """Translate a *plan_name* (case-insensitive) into its internal integer ID."""
    row = _fetchone(
        "SELECT plan_id FROM plan WHERE LOWER(name) = LOWER(?)", (plan_name,)
    )
    return int(row["plan_id"])


def list_metric_types() -> List[Tuple[str, str]]:
    """Return tuples of (metric_name, unit). Useful reconnaissance helper."""
    with _conn() as conn:
        return [tuple(r) for r in conn.execute("SELECT name, unit FROM metric_type ORDER BY metric_id")]


def get_metric_id_by_name(metric_name: str) -> int:
    row = _fetchone(
        "SELECT metric_id FROM metric_type WHERE LOWER(name) = LOWER(?)", (metric_name,)
    )
    return int(row["metric_id"])


# ---------------------------------------------------------------------------
# Metric-retrieval helpers
# ---------------------------------------------------------------------------

def list_years_for_plan_metric(plan_id: int, metric_id: int) -> List[int]:
    """Return the fiscal years for which *that* metric exists for *that* plan."""
    with _conn() as conn:
        return [r["fiscal_year"] for r in conn.execute(
            """
            SELECT fiscal_year FROM plan_metrics
            WHERE plan_id = ? AND metric_id = ?
            ORDER BY fiscal_year
            """,
            (plan_id, metric_id),
        )]


def fetch_metric_amount(plan_id: int, metric_id: int, year: int) -> float:
    """Generic accessor to pull the *amount* for a given plan/metric/year."""
    row = _fetchone(
        """
        SELECT amount FROM plan_metrics
        WHERE plan_id = ? AND metric_id = ? AND fiscal_year = ?
        """,
        (plan_id, metric_id, year),
    )
    return float(row["amount"])


# ---------------------------------------------------------------------------
# Convenience wrappers for *specific* metrics (some useful, some distractors)
# ---------------------------------------------------------------------------

def fetch_contribution_expense(plan_name: str, year: int) -> float:
    """Return contribution expense (in millions USD) for *plan_name* in *year*."""
    plan_id = get_plan_id_by_name(plan_name)
    metric_id = get_metric_id_by_name("contribution_expense")
    return fetch_metric_amount(plan_id, metric_id, year)


def fetch_total_assets(plan_name: str, year: int) -> Optional[float]:
    """Distractor: total assets held by a plan; may be NULL if not in DB."""
    plan_id = get_plan_id_by_name(plan_name)
    metric_id = get_metric_id_by_name("total_assets")
    try:
        return fetch_metric_amount(plan_id, metric_id, year)
    except ValueError:
        return None


def fetch_participant_count(plan_name: str, year: int) -> Optional[int]:
    """Distractor: number of participants in the plan."""
    plan_id = get_plan_id_by_name(plan_name)
    metric_id = get_metric_id_by_name("participant_count")
    try:
        return int(fetch_metric_amount(plan_id, metric_id, year))
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# Generic maths utilities
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float, *, precision: int = 0) -> str:
    """Return percentage change old→new as a human-readable string (e.g. "10%")"""
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero.")
    pct = (new_value - old_value) / old_value * 100.0
    fmt = f"{{:.{precision}f}}%" if precision else "{:.0f}%"
    return fmt.format(pct)


__all__ = [
    # Discovery helpers
    "list_plans",
    "get_plan_id_by_name",
    "list_metric_types",
    "get_metric_id_by_name",
    # Metric retrieval
    "list_years_for_plan_metric",
    "fetch_metric_amount",
    # Convenience wrappers (main + distractors)
    "fetch_contribution_expense",
    "fetch_total_assets",
    "fetch_participant_count",
    # Math helper
    "compute_percentage_change",
]
