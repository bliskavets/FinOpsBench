"""tools_augmented.py

Augmented tool-layer atop the database produced by
`synthetic_db_generator_augmented.py`.  Every function in this file can be
plugged directly into the `smolagent` ToolCallingAgent.  No raw SQL access is
exposed to the LLM – each helper function is a narrowly-scoped abstraction that
returns JSON-serialisable objects.

The schema (relevant pieces):
    categories(id, name, kind)
    obligation_periods(id, label, start_year, end_year)
    obligation_amounts(id, category_id, period_id, amount)
    debt_issuances(id, issue_date, principal, coupon_rate, maturity_year)

The *answer* to the evaluation question can be reached (at minimum) via the
following hop chain:
    1. call list_categories()   → obtain `id` for the desired category names
    2. call list_periods()      → locate the period whose label == "TOTAL"
    3. call get_amount_for_category_period() twice (long-term debt & total
       contract obligations) to retrieve the numeric values
    4. compute the ratio locally

Several other utility / distractor functions are included to enlarge the search
space.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Dict, Any

DEFAULT_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools)                                     #
###############################################################################

def _connect(db_path: str = DEFAULT_DB_PATH):
    """Return a read-only SQLite connection (raises if DB missing)."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"Database file '{db_path}' not found. Did you run the generator?"
        )
    uri = f"file:{os.path.abspath(db_path)}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# TOOL FUNCTIONS                                                              #
###############################################################################

def list_categories() -> List[Dict[str, Any]]:
    """Return every contractual-obligation category.

    Example element::
        {"id": 1, "name": "long-term debt", "kind": "debt"}
    """
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, name, kind FROM categories ORDER BY id;"
        ).fetchall()
    return [{"id": r[0], "name": r[1], "kind": r[2]} for r in rows]


def list_periods() -> List[Dict[str, Any]]:
    """Return the list of period descriptors.

    Example element::
        {"id": 1, "label": "TOTAL", "start_year": null, "end_year": null}
    """
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, label, start_year, end_year FROM obligation_periods ORDER BY id;"
        ).fetchall()
    return [
        {
            "id": r[0],
            "label": r[1],
            "start_year": r[2],
            "end_year": r[3],
        }
        for r in rows
    ]


def get_amount_for_category_period(category_id: int, period_id: int) -> float:
    """Return the monetary *amount* (float, millions USD) for a given category/period.

    Parameters
    ----------
    category_id : int
        Primary-key from `categories` (see `list_categories`).
    period_id : int
        Primary-key from `obligation_periods` (see `list_periods`).
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT amount
            FROM obligation_amounts
            WHERE category_id = ? AND period_id = ?;
            """,
            (category_id, period_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No amount found for category_id={category_id} & period_id={period_id}."
            )
    return float(row[0])


# --------------------------------------------------------------------------- #
#  Supplementary / distractor utilities                                       #
# --------------------------------------------------------------------------- #

def filter_categories_by_kind(kind: str) -> List[Dict[str, Any]]:
    """Return categories whose `kind` column matches the supplied string."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, name FROM categories WHERE kind = ? ORDER BY id;", (kind,)
        ).fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]


def get_debt_issuances(limit: int = 10) -> List[Dict[str, Any]]:
    """(Distractor) Return recent debt-issuance records up to `limit` rows."""
    with _connect() as conn:
        rows = conn.execute(
            "SELECT issue_date, principal, coupon_rate, maturity_year "
            "FROM debt_issuances ORDER BY issue_date DESC LIMIT ?;",
            (limit,),
        ).fetchall()
    return [
        {
            "issue_date": r[0],
            "principal": r[1],
            "coupon_rate": r[2],
            "maturity_year": r[3],
        }
        for r in rows
    ]
