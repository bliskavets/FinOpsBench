"""tools_augmented.py – Augmented set of domain-specific tools
--------------------------------------------------------------------
All functions here constitute the **only** interface that a language-model
agent may use to query the underlying SQLite database (synthetic_finance.db)
created by `synthetic_db_generator_augmented.py`.

The API is intentionally richer than strictly necessary so that an agent must
choose a correct multi-step path while being exposed to several plausible but
ultimately irrelevant alternatives.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _connect():
    """Return a short-lived SQLite connection to the finance database."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# CORE, task-relevant tools
# ---------------------------------------------------------------------------

def search_factors_by_keywords(keywords: List[str]) -> List[int]:
    """Search the *factors* catalogue for descriptions that contain **all** of
    the supplied `keywords` (case-insensitive substring match).

    Returns a list of `factor_id`s matching the criteria.  Typical use-case:
    1. Identify the *factor_id* representing a narrative such as
       "increased consumer spending at CPW" given keywords
       ["consumer", "spending", "cpw"].
    2. Pass that id to subsequent tools that locate fiscal years impacted by
       that particular factor.
    """
    if not keywords:
        return []

    conn = _connect()
    cur = conn.cursor()

    where_clauses = ["LOWER(description) LIKE ?" for _ in keywords]
    sql = "SELECT factor_id FROM factors WHERE " + " AND ".join(where_clauses)
    params = [f"%{kw.lower()}%" for kw in keywords]
    cur.execute(sql, params)
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_factor_description(factor_id: int) -> Optional[str]:
    """Return the plain-text description for a given `factor_id`.  Mainly useful
    for debugging or for an agent to verify it has located the intended
    factor.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT description FROM factors WHERE factor_id = ?", (factor_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_fiscal_years_with_factors(factor_ids: List[int], match_all: bool = True) -> List[int]:
    """Return fiscal years associated with the supplied *factor_ids*.

    If `match_all` is True (default), the function returns only those fiscal
    years that are linked with **every** factor in the list – i.e. an
    intersection.  If False, it returns fiscal years linked with *any* of the
    factors (union).
    """
    if not factor_ids:
        return []

    conn = _connect()
    cur = conn.cursor()

    if match_all and len(factor_ids) > 1:
        # Intersection approach: successively intersect fiscal-year sets.
        sql_parts = [
            "SELECT fiscal_year FROM fiscal_year_factors WHERE factor_id = ?"
            for _ in factor_ids
        ]
        query = " INTERSECT ".join(sql_parts)
        cur.execute(query, factor_ids)
    else:
        # Single factor or UNION logic.
        placeholders = ",".join(["?"] * len(factor_ids))
        query = (
            "SELECT DISTINCT fiscal_year FROM fiscal_year_factors "
            "WHERE factor_id IN (" + placeholders + ")"
        )
        cur.execute(query, factor_ids)

    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_after_tax_earnings(fiscal_year: int) -> Optional[float]:
    """Return after-tax earnings (in millions) for the specified year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT earnings_million FROM after_tax_earnings WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_previous_fiscal_year(fiscal_year: int) -> Optional[int]:
    """Return the previous fiscal year *if* it exists in the earnings table."""
    prev = fiscal_year - 1
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM after_tax_earnings WHERE fiscal_year = ?", (prev,)
    )
    exists = cur.fetchone() is not None
    conn.close()
    return prev if exists else None


def calculate_percentage_change(current_value: float, previous_value: float) -> float:
    """Utility: compute (current - previous) / previous × 100."""
    if previous_value == 0:
        raise ValueError("Cannot compute percentage change from a zero base.")
    return (current_value - previous_value) / previous_value * 100.0

# ---------------------------------------------------------------------------
# ADDITIONAL / DISTRACTOR TOOLS (not required for the correct answer)
# ---------------------------------------------------------------------------

def get_quarterly_net_sales(fiscal_year: int, quarter: int) -> Optional[float]:
    """Return *net sales* in millions for a given `fiscal_year` and `quarter`.
    This information is irrelevant for the target question but provided to
    increase the search space.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT net_sales_million
          FROM net_sales_by_quarter
         WHERE fiscal_year = ? AND quarter = ?
        """,
        (fiscal_year, quarter),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_other_metric(fiscal_year: int, metric_name: str) -> Optional[float]:
    """Retrieve a value from the generic *other_financial_metrics* table.
    Examples of available metrics include `sg&a_expense_million`.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value FROM other_financial_metrics
         WHERE fiscal_year = ? AND metric_name = ?
        """,
        (fiscal_year, metric_name),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def list_metrics_for_year(fiscal_year: int) -> List[str]:
    """Return names of all miscellaneous metrics recorded for `fiscal_year`."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT metric_name FROM other_financial_metrics WHERE fiscal_year = ?",
        (fiscal_year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_all_factors() -> List[Tuple[int, str]]:
    """Return every `(factor_id, description)` pair in the factors catalogue.
    Potentially distracts an agent with many factors that are unrelated to the
    task at hand.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT factor_id, description FROM factors")
    rows = cur.fetchall()
    conn.close()
    return rows
