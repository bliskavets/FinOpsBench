"""Augmented toolset for interacting with the synthetic_finance.db SQLite
   database created by *synthetic_db_generator_augmented.py*.

The helper functions purposefully expose **narrow slices** of the underlying
schema so that an autonomous agent has to compose several tool calls to
retrieve the pieces of information needed to answer complex questions.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
@lru_cache(maxsize=1)
def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a cached connection to the SQLite database."""
    # `check_same_thread=False` allows the same connection to be re-used in a
    # multi-threaded setting (e.g. when an LLM runtime parallelises tool calls).
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# Public, agent-callable tools
# ---------------------------------------------------------------------------

def get_company_id(company_name: str) -> int:  # type: ignore
    """Return the primary-key *id* of the company whose *name* matches the
    supplied string (case-insensitive exact match).
    """
    cur = _get_connection().cursor()
    cur.execute(
        "SELECT id FROM companies WHERE LOWER(name) = LOWER(?)", (company_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Company named '{company_name}' not found in database.")
    return row[0]


def list_company_benefit_plans(company_id: int, plan_type: str | None = None) -> List[Tuple[int, str]]:  # type: ignore
    """Return a list of (plan_id, plan_name) tuples for *company_id*.

    If *plan_type* (e.g., "401k", "PENSION") is provided, the result is
    filtered accordingly.
    """
    cur = _get_connection().cursor()
    if plan_type is None:
        cur.execute(
            "SELECT id, plan_name FROM benefit_plans WHERE company_id = ?",
            (company_id,),
        )
    else:
        cur.execute(
            """
            SELECT id, plan_name
            FROM benefit_plans
            WHERE company_id = ? AND LOWER(plan_type) = LOWER(?)
            """,
            (company_id, plan_type),
        )
    return cur.fetchall()


def get_plan_id(company_name: str, plan_type: str) -> int:  # type: ignore
    """Shortcut helper: return the *id* of the first plan of *plan_type* for the
    specified *company_name*.
    """
    company_id = get_company_id(company_name)
    plans = list_company_benefit_plans(company_id, plan_type)
    if not plans:
        raise ValueError(
            f"No plan of type '{plan_type}' found for company '{company_name}'."
        )
    # Deterministic: order by primary key in SQL ensures first plan is stable.
    return plans[0][0]


def get_plan_contributions(
    plan_id: int,
    contribution_type: str | None = None,
    fiscal_year: int | None = None,
) -> List[Tuple[int, int]]:  # type: ignore
    """Return a list of (year, amount) for *plan_id*.

    Optional filters:
        contribution_type – e.g. "MATCHING", "EMPLOYER"
        fiscal_year        – exact 4-digit year to narrow the result
    """
    sql = [
        "SELECT fiscal_year, amount FROM plan_contributions WHERE plan_id = ?"
    ]
    params: list = [plan_id]
    if contribution_type is not None:
        sql.append("AND LOWER(contribution_type) = LOWER(?)")
        params.append(contribution_type)
    if fiscal_year is not None:
        sql.append("AND fiscal_year = ?")
        params.append(fiscal_year)
    sql.append("ORDER BY fiscal_year")

    cur = _get_connection().cursor()
    cur.execute(" ".join(sql), params)
    return cur.fetchall()


def get_matching_contribution_for_year(plan_id: int, year: int) -> int:  # type: ignore
    """Return the matching contribution *amount* for *plan_id* in *year*."""
    rows = get_plan_contributions(
        plan_id=plan_id, contribution_type="MATCHING", fiscal_year=year
    )
    if not rows:
        raise ValueError(
            f"No matching contribution found for plan_id {plan_id} in {year}."
        )
    # Should be exactly one row, but we take the first just in case.
    return rows[0][1]


def add_two_numbers(a: int, b: int) -> int:  # type: ignore
    """Return *a + b* – provided as a separate tool to force multi-hop reasoning."""
    return a + b


def sum_list(numbers: List[int]) -> int:  # type: ignore
    """Return the arithmetic sum of the provided integers."""
    return sum(numbers)


# ---------------------------------------------------------------------------
# Distraction / supplementary tools (may be useful in other tasks)
# ---------------------------------------------------------------------------

def get_total_contributions_all_plans(company_id: int, year: int) -> int:  # type: ignore
    """Aggregate *all* contribution amounts across every benefit plan for
    *company_id* in the specified *year* (regardless of type). Useful for some
    analyses but **not** directly needed for the benchmark question.
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT COALESCE(SUM(amount), 0)
        FROM plan_contributions pc
        JOIN benefit_plans bp ON bp.id = pc.plan_id
        WHERE bp.company_id = ? AND pc.fiscal_year = ?
        """,
        (company_id, year),
    )
    return cur.fetchone()[0]


def get_highest_matching_year(company_name: str) -> Tuple[int, int]:  # type: ignore
    """Return (year, amount) in which *company_name* had its **largest** 401(k)
    matching contribution. Added solely as a potential distraction.
    """
    plan_id = get_plan_id(company_name, "401k")
    rows = get_plan_contributions(plan_id, contribution_type="MATCHING")
    if not rows:
        raise ValueError("No matching contributions recorded.")
    return max(rows, key=lambda t: t[1])
