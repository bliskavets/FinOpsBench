"""
Augmented Tool Set for the finance-scenario synthetic environment
-----------------------------------------------------------------
This module provides **function-level abstractions** on top of the
`synthetic_finance.db` produced by *synthetic_db_generator_augmented.py*.
The goal is to expose narrowly-scoped utilities that an autonomous agent can
compose to answer questions.  Direct SQL access is *not* exposed – each helper
encapsulates a small, well-documented slice of functionality.

The true path to the correct answer requires **multiple hops**:
1. Resolve the textual category name (e.g. "incremental_severance") to an
   internal `category_id`.
2. Fetch the severance expense amount for a given `year` and that
   `category_id`.
3. Repeat for the comparison category ("total_severance").
4. Convert the ratio into a percentage.

Additional convenience and distractor tools are provided.  They are useful for
exploring the data model, but they are *not* strictly necessary to reach the
final answer.
"""
from __future__ import annotations

import sqlite3
from functools import wraps
from typing import List, Tuple, Dict, Union

DB_PATH = "synthetic_finance.db"  # single source of truth for the DB location


def _with_connection(func):
    """Decorator: supply a sqlite connection and guarantee it is closed."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            kwargs["_conn"] = conn
            return func(*args, **kwargs)
        finally:
            conn.close()

    return wrapper

# --------------------------------------------------------------------------- #
# Category-level queries                                                       #
# --------------------------------------------------------------------------- #

@_with_connection
def list_all_expense_categories(*, _conn=None) -> List[str]:
    """Return the list of *all* category names present in the DB."""
    cur = _conn.execute("SELECT name FROM expense_categories ORDER BY name")
    return [row[0] for row in cur.fetchall()]


@_with_connection
def find_category_id(category_name: str, *, _conn=None) -> int:
    """Translate a *category_name* to its internal integer `id`.

    The lookup is *case-insensitive* and exact.
    """
    cur = _conn.execute(
        "SELECT id FROM expense_categories WHERE lower(name)=lower(?)", (category_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Expense category '{category_name}' not found in DB.")
    return int(row[0])


@_with_connection
def fuzzy_find_categories(keyword: str, *, _conn=None) -> List[Tuple[int, str]]:
    """Return list of `(id, name)` tuples whose *name* contains the given keyword.
    This helper is *not* required for the correct answer, but offers a more
    exploratory interface.
    """
    like_expr = f"%{keyword.lower()}%"
    cur = _conn.execute(
        "SELECT id, name FROM expense_categories WHERE lower(name) LIKE ? ORDER BY name",
        (like_expr,),
    )
    return [(int(cid), name) for cid, name in cur.fetchall()]

# --------------------------------------------------------------------------- #
# Amount-level queries                                                         #
# --------------------------------------------------------------------------- #

@_with_connection
def get_severance_expense_amount(year: int, category_id: int, *, _conn=None) -> float:
    """Return the severance *amount* (in thousands USD) for a `(year, category_id)`.
    Raises `ValueError` if the tuple is absent.
    """
    cur = _conn.execute(
        """
        SELECT amount FROM severance_expenses
         WHERE year = ? AND category_id = ?
        """,
        (year, category_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No severance expense row for year={year}, category_id={category_id}."
        )
    return float(row[0])

# Convenience wrapper combining the two previous hops ----------------------- #

def get_severance_expense(year: int, category_name: str) -> float:
    """High-level convenience: returns the severance expense for the given
    *year* and *category_name* (case-insensitive).
    This function still internally performs the 2-step resolution (category →
    id → amount) but packages it for ease of use.
    """
    cid = find_category_id(category_name)
    return get_severance_expense_amount(year, cid)

# --------------------------------------------------------------------------- #
# Miscellaneous & distractor utilities                                        #
# --------------------------------------------------------------------------- #

@_with_connection
def get_misc_expense(year: int, expense_type: str, *, _conn=None) -> float:
    """Return an *irrelevant* misc expense figure (distractor)."""
    cur = _conn.execute(
        "SELECT amount FROM misc_expenses WHERE year=? AND expense_type=?",
        (year, expense_type),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested misc expense not found.")
    return float(row[0])


@_with_connection
def get_benefit_payment_row(year: int, *, _conn=None) -> Dict[str, float]:
    """Return the row from the *benefit_payments* table (distractor)."""
    cur = _conn.execute(
        "SELECT benefit_payments, expected_subsidy, net_benefit\n         FROM benefit_payments WHERE year=?",
        (year,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError("No benefit payment data for requested year.")
    benefit, subsidy, net_ben = map(float, row)
    return {
        "benefit_payments": benefit,
        "expected_subsidy": subsidy,
        "net_benefit": net_ben,
    }

# --------------------------------------------------------------------------- #
# Generic helper: percentage computation                                      #
# --------------------------------------------------------------------------- #

def compute_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return a human-readable percentage string – e.g. "2.6%".
    Raises `ZeroDivisionError` if *whole* is zero.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    pct_value = part / whole * 100
    format_spec = f"{{value:.{decimals}f}}%"
    return format_spec.format(value=pct_value)
