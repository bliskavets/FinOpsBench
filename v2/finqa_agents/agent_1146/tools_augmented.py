import sqlite3
from typing import List, Tuple, Optional

"""
A library of high-level helper tools that sit on top of the **augmented** synthetic_finance.db
schema produced by `synthetic_db_generator_augmented.py`.

The goal is to expose safe, task-oriented utility functions for an LLM agent.  No raw SQL
is exposed to the agent – every function embodies a narrowly-scoped query that fulfils a
specific information need.

All monetary figures are expressed in *millions of dollars* and returned as Python floats.
Percentages are returned as human-friendly strings (e.g. "11%" or "11.3%" depending on
rounding).
"""

DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be used directly by the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# 1. Obligation-related tools (required for solving the target question)
# ---------------------------------------------------------------------------

def list_obligation_categories(obligation_type: str = "contractual") -> List[str]:
    """Return every obligation category name of the specified *obligation_type*."""
    rows = _fetch_all(
        """
        SELECT name FROM obligation_categories
        WHERE lower(obligation_type) = lower(?)
        ORDER BY name COLLATE NOCASE
        """,
        (obligation_type,),
    )
    return [r[0] for r in rows]


def find_category_name_by_keyword(keyword: str, obligation_type: str = "contractual") -> str:
    """Return the FIRST category name that contains *keyword* (case-insensitive)."""
    keyword = keyword.lower()
    for name in list_obligation_categories(obligation_type):
        if keyword in name.lower():
            return name
    raise ValueError(f"No category containing keyword '{keyword}' found for type '{obligation_type}'.")


def get_total_for_category(category_name: str) -> float:
    """Return the *total* column for the supplied category name."""
    row = _fetch_one(
        """
        SELECT ot.total_amount
        FROM obligation_totals ot
        JOIN obligation_categories oc ON oc.category_id = ot.category_id
        WHERE lower(oc.name) = lower(?)
        """,
        (category_name,),
    )
    if row is None:
        raise ValueError(f"Category '{category_name}' not found in database.")
    return float(row[0])


def list_all_totals_for_type(obligation_type: str = "contractual") -> List[float]:
    """Return a list of TOTAL amounts for every category of the given type."""
    rows = _fetch_all(
        """
        SELECT ot.total_amount
        FROM obligation_totals ot
        JOIN obligation_categories oc ON oc.category_id = ot.category_id
        WHERE lower(oc.obligation_type) = lower(?)
        """,
        (obligation_type,),
    )
    return [float(r[0]) for r in rows]

# ---------------------------------------------------------------------------
# 2. Arithmetic helper
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, round_to: int = 0) -> str:
    """Return (part / whole * 100) rounded and formatted as a percentage string."""
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    pct = round(part / whole * 100, round_to)
    if round_to == 0:
        pct = int(pct)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# 3. Distractor / non-essential tools (these are safe but irrelevant)
# ---------------------------------------------------------------------------

def fetch_share_repurchase_cost(year: int) -> float:
    """Return the total cost (in millions) of share repurchases executed in *year*."""
    row = _fetch_one(
        "SELECT total_cost FROM share_repurchases WHERE year = ?", (year,)
    )
    if row is None:
        raise ValueError(f"No share-repurchase data found for year {year}.")
    return float(row[0])


def list_acquisitions() -> List[Tuple[int, str, float]]:
    """Return (year, target_name, price) tuples for all recorded acquisitions."""
    return _fetch_all("SELECT year, target_name, price FROM acquisitions ORDER BY year")
