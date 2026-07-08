"""tools_augmented.py

A richer, higher-level toolkit that sits on top of the **augmented** synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.

The goal of this module is two-fold:
1. Provide an ergonomic, human-readable interface for language-model agents
   to fetch contractual-obligation figures without exposing raw SQL.
2. Make the reasoning path to the final answer non-trivial by purposely
   splitting information across multiple complementary tools and sprinkling
   in a bit of misleading noise.

All monetary amounts are expressed in *millions* of U.S. dollars – exactly as
stored in the database.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple, Union

# Unless the benchmark harness overrides it at import time, we assume the DB
# lives in the default location created by the DB generator.
DB_FILE = "synthetic_finance.db"

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _one_row_one_col(query: str, params: Tuple = ()) -> Optional[Union[int, str]]:
    """Run *query* (expected to yield exactly **one column and at most one
    row**) and return the scalar value, or ``None`` if no row is found."""
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.execute(query, params)
        res = cur.fetchone()
        return res[0] if res is not None else None


def _many_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_FILE) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public, agent-facing tools                                                  #
###############################################################################

# ---------------------------------------------------------------------------
# Category discovery                                                          
# ---------------------------------------------------------------------------

def list_all_contractual_obligation_categories() -> List[str]:
    """Return **all** contractual-obligation categories recorded in the DB –
    including decoy / irrelevant ones.
    
    Example return value::
        [
            "operating lease obligations",
            "capital purchase obligations",
            "short-term accruals",   # ← noise
            ...
        ]
    """
    rows = _many_rows("SELECT name FROM obligation_category ORDER BY name")
    return [r[0] for r in rows]


def list_relevant_contractual_obligation_categories() -> List[str]:
    """Return the subset of categories that are *marked as relevant* in the
    underlying disclosure table (``is_relevant == 1``).  These are the only
    categories that must be considered when solving the benchmark task."""
    rows = _many_rows(
        "SELECT name FROM obligation_category WHERE is_relevant = 1 ORDER BY name"
    )
    return [r[0] for r in rows]


def is_category_relevant(category_name: str) -> bool:
    """Given a *category name*, tell whether that category is part of the
    official disclosure table (``True``) or one of the synthetic distractors
    added to the DB (``False``)."""
    flag = _one_row_one_col(
        "SELECT is_relevant FROM obligation_category WHERE name = ?",
        (category_name,),
    )
    return bool(flag) if flag is not None else False

# ---------------------------------------------------------------------------
# Payment-period lookup                                                      
# ---------------------------------------------------------------------------

def list_payment_periods() -> List[Tuple[str, str]]:
    """Return the list of *payment periods* recorded in the DB.

    The function yields tuples ``(code, description)``, ordered by the
    canonical *sort_order* column so that consumers get a stable, human-logical
    ordering.
    
    Example::
        [
            ("LT1Y", "Payments due in less than 1 year"),
            ("Y1_3", "Payments due in 1–3 years"),
            ...
        ]
    """
    return _many_rows(
        "SELECT code, description FROM payment_period ORDER BY sort_order"
    )


def get_period_code_by_description(description: str) -> Optional[str]:
    """Translate a *human description* of a payment horizon into its compact
    internal *period code* (e.g. "LT1Y").  Returns ``None`` if the description
    cannot be found verbatim in the lookup table."""
    code = _one_row_one_col(
        "SELECT code FROM payment_period WHERE description = ?",
        (description,),
    )
    return code

# ---------------------------------------------------------------------------
# Payment amounts                                                             
# ---------------------------------------------------------------------------

def get_payment_amount_for_category_and_period(
    category_name: str, period_description: str
) -> Optional[int]:
    """Return the *amount* (in millions) associated with a given
    (category, payment‐period) pair.

    The *period* is referenced by its *description* (not by the opaque code)
    to make the agent perform an additional lookup step via
    :func:`list_payment_periods` or :func:`get_period_code_by_description`.
    
    If either the category or the period description does not exist, the
    function returns ``None``.
    """
    code = get_period_code_by_description(period_description)
    if code is None:
        return None

    amount = _one_row_one_col(
        """
        SELECT ps.amount_millions
          FROM payments_schedule ps
          JOIN obligation_category oc ON oc.id = ps.category_id
         WHERE oc.name = ?
           AND ps.period_code = ?
        """,
        (category_name, code),
    )
    return int(amount) if amount is not None else None


def sum_payments_across_categories(
    category_names: List[str], period_description: str
) -> Optional[int]:
    """Return the *sum* of payment amounts for a given list of categories over
    the specified payment period (again referenced via *description*).

    If the period description cannot be resolved this function returns
    ``None``.  Missing (category, period) tuples are silently skipped – this
    is intentional because decoy categories may lack certain periods entirely.
    """
    code = get_period_code_by_description(period_description)
    if code is None:
        return None

    if not category_names:
        return 0

    placeholders = ",".join("?" for _ in category_names)  # for the IN clause
    query = f"""
        SELECT SUM(ps.amount_millions)
          FROM payments_schedule ps
          JOIN obligation_category oc ON oc.id = ps.category_id
         WHERE oc.name IN ({placeholders})
           AND ps.period_code = ?
    """
    params = tuple(category_names) + (code,)
    total = _one_row_one_col(query, params)
    return int(total) if total is not None else 0
