"""
Augmented Toolset for the richer synthetic finance database.
----------------------------------------------------------------
These helper functions expose *just enough* abstraction for an agent to
retrieve the figures required to answer the question, but they do so in a
more granular, multi-hop fashion than the original toolset.  The agent now
has to fetch an *expense_id* first, then query totals & component slices via
that identifier.

All monetary amounts are expressed in millions of USD, exactly as stored in
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
"""

from __future__ import annotations

import os
import sqlite3
import random
from typing import List, Tuple

# ---------------------------------------------------------------------------
#  Internal helpers
# ---------------------------------------------------------------------------

DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")


def _ro_connection():
    """Open the database in read-only mode (URI parameter `mode=ro`)."""
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#  Core domain tools – required for the *correct* reasoning path
# ---------------------------------------------------------------------------

def get_category_id(category_name: str) -> int:
    """Return the primary-key id for a given expense category name
    (case-insensitive).  Raises `ValueError` if not present."""
    q = "SELECT id FROM expense_categories WHERE LOWER(name) = LOWER(?)"
    with _ro_connection() as con:
        cur = con.execute(q, (category_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category_name}' not found")
    return int(row[0])


def get_expense_id(year: int, category_name: str) -> int:
    """Return the `expenses.id` row that matches (year, category).
    The caller typically fetches a total or the component details afterwards."""
    cat_id = get_category_id(category_name)
    q = """
        SELECT id FROM expenses
        WHERE year = ? AND category_id = ?
    """
    with _ro_connection() as con:
        cur = con.execute(q, (year, cat_id))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No expense record for year={year}, category='{category_name}'")
    return int(row[0])


def get_total_expense_amount(expense_id: int) -> float:
    """Return the total_amount_million for a specific expense row."""
    q = "SELECT total_amount_million FROM expenses WHERE id = ?"
    with _ro_connection() as con:
        cur = con.execute(q, (expense_id,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Expense id {expense_id} not found")
    return float(row[0])


def list_expense_components(expense_id: int) -> List[Tuple[int, str, float]]:
    """Return a list of tuples `(component_id, component_name, amount_million)`
    for the breakdown entries linked to a given expense."""
    q = """
        SELECT c.id, c.name, eb.amount_million
        FROM expense_breakdown eb
        JOIN components c ON c.id = eb.component_id
        WHERE eb.expense_id = ?
    """
    with _ro_connection() as con:
        rows = con.execute(q, (expense_id,)).fetchall()
    return [(int(cid), str(name), float(amt)) for cid, name, amt in rows]


def get_component_amount(expense_id: int, keyword: str) -> float:
    """Return the amount for the *first* component whose name contains the
    supplied keyword (case-insensitive) within the specified expense row."""
    kw_lower = keyword.lower()
    for _cid, name, amt in list_expense_components(expense_id):
        if kw_lower in name.lower():
            return amt
    raise ValueError(
        f"No component containing keyword '{keyword}' found for expense id {expense_id}")


# ---------------------------------------------------------------------------
#  Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def list_years() -> List[int]:
    """Return all fiscal years present in the database (sorted)."""
    with _ro_connection() as con:
        rows = con.execute("SELECT year FROM fiscal_years ORDER BY year").fetchall()
    return [int(r[0]) for r in rows]


def list_categories() -> List[str]:
    """Return all distinct expense category names (alphabetical)."""
    with _ro_connection() as con:
        rows = con.execute("SELECT name FROM expense_categories ORDER BY name").fetchall()
    return [str(r[0]) for r in rows]


def get_random_component(year: int, category_name: str) -> Tuple[str, float]:
    """Return a random component (name, amount) for the chosen expense row.
    This can act as an exploration helper but is *not* essential to answering
    the target question."""
    exp_id = get_expense_id(year, category_name)
    comps = list_expense_components(exp_id)
    if not comps:
        raise ValueError("No components available for the specified expense")
    _cid, name, amt = random.choice(comps)
    return name, amt
