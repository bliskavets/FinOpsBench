"""tools_augmented.py

Higher-level abstractions for interacting with the *augmented* synthetic
finance database built by `synthetic_db_generator_augmented.py`.

Design goals
------------
1. Keep the raw SQL hidden – the agent only sees well-named Python
   functions ("tools").
2. Encourage multi-step reasoning by splitting the information-retrieval
   path into several small utilities instead of a single, monolithic
   helper.
3. Add a handful of irrelevant / distracting tools that interact with
   data not needed for the final answer.

All monetary amounts are stored in *millions* of U.S. dollars.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal, non-exposed helpers ---------------------------------------------
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

def list_all_obligation_categories() -> List[str]:
    """
    Return the *names* (strings) of **all** obligation categories present in
    the database, regardless of their type.
    """
    rows = _fetchall("SELECT category_name FROM obligation_categories ORDER BY category_name")
    return [r[0] for r in rows]


def find_obligation_categories(keyword: str) -> List[str]:
    """
    Fuzzy helper: return every obligation category whose *name* contains the
    provided `keyword` (case-insensitive).

    This can be used by an autonomous agent to discover the exact, canonical
    spelling of a category.
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        """
        SELECT category_name
          FROM obligation_categories
         WHERE LOWER(category_name) LIKE ?
        """,
        (pattern,),
    )
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> Optional[int]:
    """
    Resolve a category name to its internal database ID.  Most callers will
    not need this directly, but it is a useful low-level primitive for
    chained calls.
    """
    row = _fetchone(
        """
        SELECT category_id
          FROM obligation_categories
         WHERE category_name = ?
        """,
        (category_name,),
    )
    return row[0] if row else None


def get_obligation_total_by_category(category_name: str) -> Optional[float]:
    """
    Retrieve the *pre-aggregated* total amount for a specific obligation
    `category_name` (in millions of dollars).
    """
    row = _fetchone(
        """
        SELECT ot.total_amount
          FROM obligation_totals ot
          JOIN obligation_categories oc ON oc.category_id = ot.category_id
         WHERE oc.category_name = ?
        """,
        (category_name,),
    )
    return row[0] if row else None


def get_total_contractual_obligations() -> Optional[float]:
    """
    Return the overall total of *all* contractual obligations (millions of
    dollars).  This is stored in the `contractual_rollups` table.
    """
    row = _fetchone(
        "SELECT total_amount FROM contractual_rollups WHERE rollup_name = ?",
        ("total_contractual_obligations",),
    )
    return row[0] if row else None


def get_yearly_breakdown(category_name: str) -> Dict[str, float]:
    """
    Provide a dictionary mapping each period (e.g. "2012", "later") to the
    obligation amount for the specified category.  Useful for more granular
    analyses – *not* required to solve the current question.
    """
    rows = _fetchall(
        """
        SELECT period, amount
          FROM obligation_yearly_breakdown ob
          JOIN obligation_categories oc ON oc.category_id = ob.category_id
         WHERE oc.category_name = ?
        """,
        (category_name,),
    )
    return {period: amt for period, amt in rows}

# ---------------------------------------------------------------------------
# Intentionally irrelevant helpers (decoys) ---------------------------------
# ---------------------------------------------------------------------------

def get_dummy_operating_expense(expense_name: str) -> Optional[Dict[str, float]]:
    """
    Return projected dummy operating expense figures for the supplied
    `expense_name`.  These numbers have *no* bearing on the contractual
    obligation question but may look tempting to an uninformed agent.
    """
    row = _fetchone(
        """
        SELECT projected_2012, projected_2013, projected_2014
          FROM dummy_operating_expenses
         WHERE expense_name = ?
        """,
        (expense_name,),
    )
    if row is None:
        return None
    return {"2012": row[0], "2013": row[1], "2014": row[2]}

# ---------------------------------------------------------------------------
# Generic numerical helper ---------------------------------------------------
# ---------------------------------------------------------------------------

def compute_percentage(part: float, whole: float, round_to_int: bool = True) -> str:
    """
    Calculate what percentage `part` is of `whole`.

    If `round_to_int` is True (default), the result is rounded to the nearest
    integer and returned as a string with a trailing "%".
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage because the denominator is zero.")

    pct = (part / whole) * 100
    pct_rounded = round(pct) if round_to_int else pct
    return f"{int(pct_rounded)}%" if round_to_int else f"{pct_rounded}%"