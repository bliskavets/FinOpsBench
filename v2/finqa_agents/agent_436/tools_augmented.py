"""tools_augmented.py
================================================
High-level, human-readable helper functions that an
agent can call in order to navigate the *augmented*
synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The schema (recap)
------------------
1. plans (id, category, approved_status, description)
2. plan_metrics (id, plan_id, year, shares, weighted_price, securities_left)

An agent must typically:
• discover the right *plan* (approved vs. not-approved)
• fetch the relevant *year’s* metrics (2014 per 10-K excerpt)
• multiply shares × weighted_price to obtain dollar value
• translate to millions of USD

The functions below are intentionally granular so that
solving the task requires multiple consecutive tool calls.
"""
from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"  # default path used by the generators

# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exposed as a public tool)
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple) -> List[Tuple]:
    """Execute the SQL query and return *all* resulting rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools – visible to the agent
# ---------------------------------------------------------------------------

def list_plan_categories(approved_only: bool = False) -> List[str]:
    """Return a list of available plan categories.

    Parameters
    ----------
    approved_only : bool, default False
        When True the function returns only those plans whose
        approved_status = 'approved'.
    """
    if approved_only:
        q = "SELECT category FROM plans WHERE approved_status = 'approved'"
        params = ()
    else:
        q = "SELECT category FROM plans"
        params = ()
    return [row[0] for row in _run_query(q, params)]


def get_plan_id_by_category(category: str) -> Optional[int]:
    """Return the *id* of a plan given its textual category."""
    rows = _run_query(
        "SELECT id FROM plans WHERE LOWER(category) = LOWER(?) LIMIT 1", (category,)
    )
    if not rows:
        return None
    return int(rows[0][0])


def list_available_years(plan_id: int) -> List[int]:
    """Return a list of disclosure years for which metrics exist for the plan."""
    rows = _run_query(
        "SELECT DISTINCT year FROM plan_metrics WHERE plan_id = ? ORDER BY year", (plan_id,)
    )
    return [int(r[0]) for r in rows]


def fetch_shares(plan_id: int, year: int) -> Optional[int]:
    """Return the number of *shares* for a given plan/year combination."""
    rows = _run_query(
        "SELECT shares FROM plan_metrics WHERE plan_id = ? AND year = ?", (plan_id, year)
    )
    if not rows or rows[0][0] is None:
        return None
    return int(rows[0][0])


def fetch_weighted_price(plan_id: int, year: int) -> Optional[float]:
    """Return the weighted-average exercise *price* for a given plan/year."""
    rows = _run_query(
        "SELECT weighted_price FROM plan_metrics WHERE plan_id = ? AND year = ?",
        (plan_id, year),
    )
    if not rows or rows[0][0] is None:
        return None
    return float(rows[0][0])

# ---------------------------------------------------------------------------
# Convenience math helpers
# ---------------------------------------------------------------------------

def compute_plan_dollar_value(shares: int, weighted_price: float) -> float:
    """Multiply *shares* × *weighted_price* to obtain total dollars."""
    return shares * weighted_price


def convert_to_millions(amount_dollars: float, decimals: int = 1) -> float:
    """Convert raw dollars to millions and round to the desired precision."""
    return round(amount_dollars / 1_000_000, decimals)

# ---------------------------------------------------------------------------
# (Optional) extra utility – may mislead an inattentive agent
# ---------------------------------------------------------------------------

def get_most_recent_year(plan_id: int) -> Optional[int]:
    """Return the *maximum* year for which metrics exist (could be > 2014)."""
    rows = _run_query(
        "SELECT MAX(year) FROM plan_metrics WHERE plan_id = ?", (plan_id,)
    )
    if not rows or rows[0][0] is None:
        return None
    return int(rows[0][0])
