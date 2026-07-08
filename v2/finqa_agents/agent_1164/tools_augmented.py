"""tools_augmented.py
A richer collection of helper utilities for interacting with the *augmented* 
synthetic_finance.db produced by **synthetic_db_generator_augmented.py**.  The
functions are deliberately organised so that an agent must string several of
them together (multi-hop) to obtain the final answer.  Some seemingly useful
but ultimately irrelevant helpers are also included to increase the search
space.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Optional
from functools import lru_cache

###########################################################################
# Low-level DB helpers (NOT exposed as tools)                             #
###########################################################################

DB_PATH: str = "synthetic_finance.db"  # default location – can be overwritten

def _open_conn():
    """Return a read-only connection (auto-committed) to the SQLite DB."""
    # SQLite doesn’t enforce read-only, but we promise not to write.
    return sqlite3.connect(DB_PATH)

###########################################################################
# Public-facing utilities (TOOLS)                                         #
###########################################################################

def list_available_years() -> List[int]:
    """Return a sorted list with every fiscal year present in the DB."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT DISTINCT year FROM years ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def list_reorg_categories_for_year(year: int) -> List[str]:
    """Return every category that has *either* charges or credits in *year*."""
    query = """
        SELECT DISTINCT c.name
        FROM categories c
        JOIN (
            SELECT category_id FROM reorg_charges rc JOIN years y ON rc.year_id = y.id WHERE y.year = ?
            UNION
            SELECT category_id FROM reorg_credits rcr JOIN years y2 ON rcr.year_id = y2.id WHERE y2.year = ?
        ) x ON c.id = x.category_id
        ORDER BY c.name COLLATE NOCASE;
    """
    with _open_conn() as conn:
        cur = conn.execute(query, (year, year))
        return [row[0] for row in cur.fetchall()]


@lru_cache(maxsize=None)
def _category_id(name: str) -> int:
    with _open_conn() as conn:
        cur = conn.execute("SELECT id FROM categories WHERE LOWER(name)=LOWER(?);", (name,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{name}' not found in DB")
        return row[0]


@lru_cache(maxsize=None)
def _year_id(year_int: int) -> int:
    with _open_conn() as conn:
        cur = conn.execute("SELECT id FROM years WHERE year=?;", (year_int,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year_int} not found in DB")
        return row[0]


def get_total_charges(year: int, category_exact_name: str) -> float:
    """Return the *gross* charges (positive number) for *category* in *year*.
    If the pair has no entry, 0.0 is returned.  (One hop of the final answer.)
    """
    qry = (
        "SELECT COALESCE(SUM(amount), 0) FROM reorg_charges "
        "WHERE year_id = ? AND category_id = ?;"
    )
    with _open_conn() as conn:
        cur = conn.execute(qry, (_year_id(year), _category_id(category_exact_name)))
        return float(cur.fetchone()[0])


def get_total_credits(year: int, category_exact_name: str) -> float:
    """Return the *gross* credits (positive) for *category* in *year*. 0 if none."""
    qry = (
        "SELECT COALESCE(SUM(amount), 0) FROM reorg_credits "
        "WHERE year_id = ? AND category_id = ?;"
    )
    with _open_conn() as conn:
        cur = conn.execute(qry, (_year_id(year), _category_id(category_exact_name)))
        return float(cur.fetchone()[0])


def get_net_reorg_amount(year: int, category_exact_name: str) -> float:
    """Return NET amount = charges − credits for the given (year, category)."""
    charges = get_total_charges(year, category_exact_name)
    credits = get_total_credits(year, category_exact_name)
    return charges - credits


def compute_percentage_change(new_val: float, old_val: float, precision: int = 1) -> str:
    """Format percentage change from *old_val* ➜ *new_val* with sign and %."""
    if old_val == 0:
        raise ZeroDivisionError("old_val cannot be zero when computing % change")
    pct = (new_val - old_val) / old_val * 100.0
    formatted = f"{pct:.{precision}f}%"
    if formatted.startswith("+"):  # strip leading + for positive numbers
        formatted = formatted[1:]
    return formatted


###############################################################################
# Composite helpers (multi-hop friendly)                                    #
###############################################################################

def percentage_change_for_category(category_exact_name: str, year_new: int, year_old: int, precision: int = 1) -> str:
    """High-level helper that joins *three* lower-level tools:
        • get_net_reorg_amount (twice)
        • compute_percentage_change
    Returns the formatted percent string.  Agents *may* call this directly,
    but they can also replicate the logic themselves by composing the lower
    abstractions step-by-step.
    """
    new_val = get_net_reorg_amount(year_new, category_exact_name)
    old_val = get_net_reorg_amount(year_old, category_exact_name)
    return compute_percentage_change(new_val, old_val, precision)


###############################################################################
# Distraction helpers (potential traps)                                     #
###############################################################################

def get_categories_sorted_by_net(year: int, descending: bool = True, limit: Optional[int] = None) -> List[Tuple[str, float]]:
    """Return categories with their net amounts for *year*, sorted by magnitude.
    This can distract the agent towards largest net amounts, which is *not*
    necessarily what is needed to answer the question.
    """
    categories = list_reorg_categories_for_year(year)
    results: List[Tuple[str, float]] = [(cat, get_net_reorg_amount(year, cat)) for cat in categories]
    results.sort(key=lambda x: x[1], reverse=descending)
    if limit is not None:
        results = results[: limit]
    return results
