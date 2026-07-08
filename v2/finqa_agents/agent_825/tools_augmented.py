import sqlite3
from typing import List, Dict, Optional

"""
Augmented toolset that provides controlled, high-level access to the synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

All helpers purposefully hide the underlying SQL schema so that an agent has
no direct visibility into primary-/foreign-keys or column names.  The tools
are designed to require several hops of reasoning to obtain the final answer
for the current question (percentage of long-term-debt payments deferred until
after FY-2024).  Some additional, non-essential utilities are included as
potential distractions.
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple = ()) -> Optional[tuple]:
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchone()
    finally:
        con.close()


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_obligation_categories() -> List[str]:
    """Return the complete set of obligation category names (sorted alphabetically)."""
    rows = _fetch_all("SELECT category_name FROM obligation_categories ORDER BY category_name;")
    return [r[0] for r in rows]


def get_category_details(category_name: str) -> Dict[str, str]:
    """Return metadata (obligation_type, notes) for a given category name."""
    row = _fetch_one(
        "SELECT obligation_type, notes FROM obligation_categories WHERE category_name = ?;",
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Unknown obligation category: {category_name}")
    return {"obligation_type": row[0], "notes": row[1]}


def list_payment_periods() -> List[str]:
    """Return the canonical labels for all payment periods (ordered as stored)."""
    rows = _fetch_all("SELECT label FROM payment_periods ORDER BY id;")
    return [r[0] for r in rows]


def describe_payment_period(label: str) -> Dict[str, Optional[int]]:
    """For a given period label, return its start & end fiscal-year boundaries.

    The open-ended buckets (e.g. *after_2024*) will have *None* as the end
    fiscal-year.
    """
    row = _fetch_one(
        "SELECT start_fy, end_fy FROM payment_periods WHERE label = ?;",
        (label,),
    )
    if row is None:
        raise ValueError(f"Unknown period label: {label}")
    return {"start_fy": row[0], "end_fy": row[1]}


def get_payment_amount(category_name: str, period_label: str) -> float:
    """Return the monetary amount (in millions) for *category_name* in *period_label*."""
    row = _fetch_one(
        """
        SELECT ps.amount
        FROM payment_schedule ps
        JOIN obligation_categories oc ON oc.id = ps.category_id
        JOIN payment_periods pp       ON pp.id = ps.period_id
        WHERE oc.category_name = ? AND pp.label = ?;
        """,
        (category_name, period_label),
    )
    if row is None:
        raise ValueError(
            f"No amount found for category '{category_name}' in period '{period_label}'."
        )
    return float(row[0])


def get_categories_by_type(obligation_type: str) -> List[str]:
    """Return all categories that share a given *obligation_type* (e.g. "debt")."""
    rows = _fetch_all(
        "SELECT category_name FROM obligation_categories WHERE obligation_type = ? ORDER BY category_name;",
        (obligation_type,),
    )
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# A couple of intentionally irrelevant (decoy) tools ------------------------
# ---------------------------------------------------------------------------

def get_average_interest_rate_on_debt() -> float:
    """Return the weighted average coupon rate for the company’s outstanding debt.

    Note: this figure is irrelevant for the percentage-of-principal calculation
    requested in the current question, but might look tempting to an inattentive
    agent.
    """
    # Hard-coded realistic-looking figure pulled from nowhere.
    return 4.25


def list_recent_refinancing_transactions() -> List[Dict[str, str]]:
    """Provide a summary of the most recent debt refinancing transactions.

    Pure distraction; does *not* help solving the contractual-obligation table
    percentage problem.
    """
    return [
        {"date": "2023-05-15", "amount": "€500m", "instrument": "Senior Notes 4.875% 2031"},
        {"date": "2022-11-01", "amount": "$750m", "instrument": "Term Loan B repricing"},
    ]
