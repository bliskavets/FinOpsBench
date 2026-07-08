"""tools_augmented.py – Higher-level interface for the *augmented* synthetic finance DB

This module exposes a set of tool-functions that a reasoning agent can call in
order to gather information from the database and perform basic numerical
operations.  The surface deliberately offers both *atomic* utilities (e.g.
look-up a single expense figure) as well as *composite* helpers; consequently,
there is usually more than one viable sequence of calls that leads to the final
answer.  A handful of distraction tools are thrown in to increase the search
space.

Every function is designed to be "agent-friendly":
  • Self-contained state (no hidden globals besides the DB path)
  • Clear, human-readable docstrings which double as the tool description that
    LLM frameworks like `smol-agents` pick up automatically.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
#  INTERNALS
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    """Return a *read-only* connection to the SQLite DB (shared row factory)."""
    conn = sqlite3.connect(str(_DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


# ---------------------------------------------------------------------------
#  DOMAIN-SPECIFIC TOOLS – EXPENSES
# ---------------------------------------------------------------------------

def list_expense_categories(rental_only: bool | None = None) -> List[str]:
    """Return the names of expense categories.

    Parameters
    ----------
    rental_only : bool | None, optional
        • ``True``  – include *only* categories flagged as rental-related
        • ``False`` – include *only* non-rental categories
        • ``None``  – include *all* categories (default)
    """
    query = "SELECT name FROM expense_categories"
    params: tuple = ()
    if rental_only is True:
        query += " WHERE is_rental = 1"
    elif rental_only is False:
        query += " WHERE is_rental = 0"
    query += " ORDER BY name ASC;"

    with _connect() as conn:
        cur = conn.execute(query, params)
        return [str(r["name"]) for r in cur.fetchall()]


def is_rental_category(category_name: str) -> bool | None:
    """Tell whether *category_name* is tagged as rental-related.

    Returns ``None`` if the category does not exist.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT is_rental FROM expense_categories WHERE name = ?;",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return bool(row["is_rental"])


def get_expense_amount(year: int, category_name: str) -> Optional[float]:
    """Retrieve the *amount (in millions USD)* booked in a given *year* for the
    specified *category_name*.

    Returns ``None`` if either the category or the (year, category) pair is not
    present in the DB.
    """
    # Resolve category_id
    with _connect() as conn:
        cur = conn.execute(
            "SELECT category_id FROM expense_categories WHERE name = ?;",
            (category_name,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        cat_id = int(row["category_id"])

        cur = conn.execute(
            "SELECT amount_million FROM yearly_expenses WHERE year = ? AND category_id = ?;",
            (year, cat_id),
        )
        amt_row = cur.fetchone()
        if amt_row is None:
            return None
        return float(amt_row["amount_million"])


def get_total_rental_expense(year: int) -> Optional[float]:
    """Compute the *total* rental expense for *year* by aggregating all rows that
    belong to rental categories.  This is purposely implemented as an
    aggregation rather than reading the pre-calculated total so that the agent
    has the option to do the summation itself instead of calling this helper.
    """
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT SUM(amount_million) AS total
            FROM   yearly_expenses      ye
                   JOIN expense_categories ec USING (category_id)
            WHERE  ye.year = ? AND ec.is_rental = 1;
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None or row["total"] is None:
            return None
        return float(row["total"])


# ---------------------------------------------------------------------------
#  DISTRACTION TOOLS  (non-essential for the question)
# ---------------------------------------------------------------------------

def get_revenue(year: int) -> Optional[float]:
    """Return the company revenue (*billions* USD) for *year* – irrelevant to the
    rental-expense computation but available to confuse unsophisticated agents.
    """
    with _connect() as conn:
        cur = conn.execute("SELECT revenue_bn FROM revenues WHERE year = ?;", (year,))
        row = cur.fetchone()
        return None if row is None else float(row["revenue_bn"])


def get_capex(year: int) -> Optional[float]:
    """Return the capital expenditures (*millions* USD) for *year* – another
    potential distraction.
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT capex_mn FROM capital_expenditures WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return None if row is None else float(row["capex_mn"])


# ---------------------------------------------------------------------------
#  GENERIC NUMERIC HELPERS (reuse from minimal toolset)
# ---------------------------------------------------------------------------

def percentage_change(from_value: float, to_value: float) -> float:
    """Compute the percentage change from *from_value* to *to_value*.

    Formula: ``(to_value - from_value) / from_value * 100``
    """
    if from_value == 0:
        raise ValueError("Cannot compute percentage change from a base of 0.")
    return (to_value - from_value) / from_value * 100.0


# ---------------------------------------------------------------------------
#  CONVENIENCE WRAPPER (one-hop solution)
# ---------------------------------------------------------------------------

def rental_expense_change(year_start: int, year_end: int) -> float | None:
    """Return the **percentage change** in total rental expenses between two years.

    Internally calls :pyfunc:`get_total_rental_expense` plus
    :pyfunc:`percentage_change`.  Provided as a shortcut – an agent can decide
    to invoke lower-level primitives instead if it wants to demonstrate a longer
    reasoning chain.
    """
    start_total = get_total_rental_expense(year_start)
    end_total = get_total_rental_expense(year_end)
    if start_total is None or end_total is None:
        return None
    return percentage_change(start_total, end_total)
