"""tools_augmented.py
A richer toolbox built on top of the *augmented* synthetic_finance.db produced by
synthetic_db_generator_augmented.py.  None of the functions expose raw SQL –
instead they wrap specific queries that an agent can combine to reach the
answer.

There are intentionally more tools than strictly necessary.  Some give partial
information, some operate on completely irrelevant tables; this should make the
search space larger and encourage multi-hop reasoning.
"""

from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_conn():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "Database not found. Run synthetic_db_generator_augmented.py first."
        )
    # row_factory lets us access columns by name → easier to maintain
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
# TOOLS operating on plans & payment_periods (MAIN PATH)
# ---------------------------------------------------------------------------

def search_plans(keyword: str) -> List[Tuple[int, str]]:
    """
    Search retirement / benefit plans whose *plan_name* contains the supplied
    keyword (case-insensitive).

    Returns a list of tuples (plan_id, plan_name).
    """
    keyword_like = f"%{keyword.lower()}%"
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT plan_id, plan_name
            FROM plans
            WHERE LOWER(plan_name) LIKE ?
            ORDER BY plan_id
            """,
            (keyword_like,),
        )
        return [(row["plan_id"], row["plan_name"]) for row in cur.fetchall()]


def get_payment_period_amount(plan_id: int, label: str) -> float:
    """
    Return the anticipated benefit payment (in millions) for a *specific* plan
    and period label.  The label may be a single year like "2015" or a
    multi-year bucket such as "2016-2020".
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM payment_periods
            WHERE plan_id = ? AND label = ?
            """,
            (plan_id, label),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No payment information found for plan_id={plan_id}, label='{label}'."
            )
        return float(row["amount_millions"])


def list_period_labels(plan_id: int) -> List[str]:
    """List all available period labels for a given plan (ordered chronologically)."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT label FROM payment_periods
            WHERE plan_id = ?
            ORDER BY start_year
            """,
            (plan_id,),
        )
        return [row["label"] for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# TOOLS exposing *yearly* payments (ALTERNATIVE PATH, more granular)
# ---------------------------------------------------------------------------

def get_yearly_payment(plan_id: int, year: int) -> float:
    """Return the anticipated benefit payment (in millions) for a specific year."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM yearly_payments
            WHERE plan_id = ? AND year = ?
            """,
            (plan_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No yearly payment found for plan_id={plan_id}, year={year}."
            )
        return float(row["amount_millions"])


def sum_yearly_payments(plan_id: int, start_year: int, end_year: int) -> float:
    """
    Sum anticipated payments (in millions) for the inclusive range
    *start_year* … *end_year* for the given plan.
    """
    if start_year > end_year:
        raise ValueError("start_year must not exceed end_year")
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT SUM(amount_millions) AS total
            FROM yearly_payments
            WHERE plan_id = ? AND year BETWEEN ? AND ?
            """,
            (plan_id, start_year, end_year),
        )
        row = cur.fetchone()
        return float(row["total"] or 0.0)


# ---------------------------------------------------------------------------
# Distractor / Noise TOOLS (do **not** help answer the question)
# ---------------------------------------------------------------------------

def get_random_employee_profile() -> dict:
    """Return a random employee profile (noise)."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT * FROM employee_profiles ORDER BY RANDOM() LIMIT 1")
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("No employee profiles in DB (unexpected).")
        return dict(row)


def list_employee_contributions(employee_id: int) -> List[Tuple[int, int, float]]:
    """
    Return all contribution records for a specific employee.

    Each tuple is (year, plan_id, contribution_millions).
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT year, plan_id, contribution_millions
            FROM contribution_records
            WHERE employee_id = ?
            ORDER BY year
            """,
            (employee_id,),
        )
        return [(row["year"], row["plan_id"], row["contribution_millions"]) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# __all__ so that agent frameworks can discover tool names automatically
# ---------------------------------------------------------------------------

__all__ = [
    # Main useful tools
    "search_plans",
    "get_payment_period_amount",
    "list_period_labels",
    # Alternative path tools
    "get_yearly_payment",
    "sum_yearly_payments",
    # Distractor tools
    "get_random_employee_profile",
    "list_employee_contributions",
]
