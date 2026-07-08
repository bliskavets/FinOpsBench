"""tools_augmented.py
================================
A richer, *augmented* tool-kit that sits on top of the more complicated
SQLite schema created by ``synthetic_db_generator_augmented.py``.

The schema now consists of three tables (see the generator for details):
    • categories(id, name)
    • annual_amounts(id, year, category_id, amount_mil, description)
    • yoy_changes(id, year_from, year_to, category_id, change_mil, description)

The helper functions below are the **only surface** the eventual agent is
allowed to call – *direct SQL access is prohibited*.  Some of the tools are
useful for the real task (investing-activity cash used in 2010) while others
are benign distractors.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Optional, Tuple

_DB_PATH = "synthetic_finance.db"  # default location used by all tools

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility: run a read-only query and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _get_category_id(name: str) -> Optional[int]:
    rows = _query_db("SELECT id FROM categories WHERE name = ?;", (name.lower(),))
    return rows[0][0] if rows else None


# ==========================================================================
# EXPOSED TOOLS – the public interface that an agent can invoke
# ==========================================================================

# --- 1.  Meta / discovery helpers ------------------------------------------------

def list_available_categories() -> List[str]:
    """Return all category names present in the database (e.g., 'investing')."""
    rows = _query_db("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def list_years_for_category(category_name: str) -> List[int]:
    """Return a sorted list of *years* that have a recorded *annual_amounts*
    row for the given *category_name*."""
    cid = _get_category_id(category_name)
    if cid is None:
        raise ValueError(f"Category '{category_name}' not found in database.")
    rows = _query_db(
        "SELECT year FROM annual_amounts WHERE category_id = ? ORDER BY year ASC;",
        (cid,),
    )
    return [r[0] for r in rows]


# --- 2.  Core financial data -----------------------------------------------------

def get_annual_amount(category_name: str, year: int) -> float:
    """Return the *amount_mil* for (category, year).

    If the row does **not** exist (e.g., investing 2010 is intentionally
    missing), a ``ValueError`` is raised.
    """
    cid = _get_category_id(category_name)
    if cid is None:
        raise ValueError(f"Category '{category_name}' not found.")

    rows = _query_db(
        """
        SELECT amount_mil FROM annual_amounts
        WHERE category_id = ? AND year = ?;
        """,
        (cid, year),
    )
    if not rows:
        raise ValueError(
            f"No annual amount for category '{category_name}' in year {year}."
        )
    return rows[0][0]


def safe_get_annual_amount(category_name: str, year: int) -> Optional[float]:
    """Same as ``get_annual_amount`` but returns *None* instead of raising if
    the amount is missing.  Useful when an agent wants to *probe* which years
    are present without triggering an exception.
    """
    try:
        return get_annual_amount(category_name, year)
    except ValueError:
        return None


def get_yoy_change(category_name: str, year_from: int, year_to: int) -> float:
    """Return the *change_mil* recorded for (year_from → year_to, category).

    Positive number means an *increase* from *year_from* to *year_to*.
    """
    if year_to != year_from + 1:
        raise ValueError("Only consecutive year pairs are stored for YoY data.")

    cid = _get_category_id(category_name)
    if cid is None:
        raise ValueError(f"Category '{category_name}' not found.")

    rows = _query_db(
        """
        SELECT change_mil FROM yoy_changes
        WHERE category_id = ? AND year_from = ? AND year_to = ?;
        """,
        (cid, year_from, year_to),
    )
    if not rows:
        raise ValueError(
            f"No YoY change recorded for {category_name} {year_from}->{year_to}."
        )
    return rows[0][0]


# --- 3.  Convenience arithmetic helpers -----------------------------------------

def subtract(a: float, b: float) -> float:
    """Return ``a − b`` (handy when the agent avoids inline arithmetic)."""
    return a - b


def add(a: float, b: float) -> float:
    """Return ``a + b`` – symmetric sibling of *subtract* for completeness."""
    return a + b


# --- 4.  *Distractor* helpers (irrelevant to the final answer) -------------------

def get_operating_cashflow(year: int) -> float:
    """Return a random synthetic operating cash-flow amount.  Present purely as
    distraction – *not* required for the real task – but still fully
    functional so that an unwary agent can waste calls on it."""
    return get_annual_amount("operating", year)


def get_financing_cashflow(year: int) -> float:
    """Analogous distractor for the 'financing' category."""
    return get_annual_amount("financing", year)
