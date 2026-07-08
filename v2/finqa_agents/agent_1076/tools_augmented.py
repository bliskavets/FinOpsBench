"""
Tools (Augmented)
=================
A richer collection of helper functions that sit on top of the **augmented**
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
The goal is to expose multiple, fine-grained abstractions so that an agent
has to compose several of them to retrieve the information necessary to
answer the target question.  A handful of distracting tools are included
as well.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _open_conn() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite DB at {DB_PATH}.  Run synthetic_db_generator_augmented.py first."
        )
    # `detect_types` for future-proofing, not strictly required here.
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)


# ---------------------------------------------------------------------------
# Core tools – potentially useful to reach the answer
# ---------------------------------------------------------------------------

def list_benefit_plan_categories() -> List[str]:
    """Return all distinct categories of benefit plans (e.g., retirement, health)."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT category
            FROM benefit_plan
            ORDER BY category;
            """
        )
        return [row[0] for row in cur.fetchall()]


def get_plans_by_category(category: str) -> List[str]:
    """Return the names of all benefit plans that belong to *category*."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT plan_name
            FROM benefit_plan
            WHERE category = ?
            ORDER BY plan_name;
            """,
            (category,),
        )
        return [row[0] for row in cur.fetchall()]


def get_plan_id(plan_name: str) -> int:
    """Obtain the internal *plan_id* for a given *plan_name*."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT plan_id
            FROM benefit_plan
            WHERE plan_name = ?;
            """,
            (plan_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown benefit plan: {plan_name}")
        return int(row[0])


def list_metrics_for_plan(plan_name: str) -> List[str]:
    """List all financial metrics recorded for *plan_name* (e.g., contribution)."""
    pid = get_plan_id(plan_name)
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT DISTINCT metric
            FROM plan_expense
            WHERE plan_id = ?
            ORDER BY metric;
            """,
            (pid,),
        )
        return [row[0] for row in cur.fetchall()]


def get_plan_expense_by_id(plan_id: int, fiscal_year: int, metric: str = "contribution") -> float:
    """Retrieve *amount_millions* for (*plan_id*, *fiscal_year*, *metric*)."""
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT amount_millions
            FROM plan_expense
            WHERE plan_id = ? AND fiscal_year = ? AND metric = ?;
            """,
            (plan_id, fiscal_year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No {metric} data for plan_id={plan_id} in fiscal_year={fiscal_year}."
            )
        return float(row[0])


def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Standard percentage-change formula (positive => increase)."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero baseline.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(pct: float) -> str:
    """Utility to format a percentage, stripping decimals for whole numbers."""
    if abs(pct - round(pct)) < 1e-9:
        return f"{int(round(pct))}%"
    return f"{pct:.2f}%"

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for final answer)
# ---------------------------------------------------------------------------

def get_equity_comp_expense(plan_name: str, grant_year: int) -> Optional[float]:
    """Return the *equity_compensation* expense for a given plan & year, if any.
    These numbers are irrelevant to the target question but may lure an agent.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT expense_millions
            FROM equity_compensation
            WHERE plan_name = ? AND grant_year = ?;
            """,
            (plan_name, grant_year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def describe_plan(plan_name: str) -> str:
    """Return a textual stub description for *plan_name*."""
    return f"Synthetic description of benefit plan '{plan_name}'."