#!/usr/bin/env python3
"""
tools_augmented.py

An *augmented* collection of helper functions that wrap the SQLite database
produced by ``synthetic_db_generator_augmented.py``.  The agent **must** rely on
these abstractions – *direct SQL is not allowed*.

The design purposefully introduces indirection so that solving the target
question requires multiple tool invocations.  At the same time, a handful of
extra / irrelevant helpers are provided to increase the search space and make
the environment more challenging.

All currency amounts are expressed in **US$ billions** unless stated otherwise.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# Location of the SQLite DB (same folder as this file)
_DB_PATH = Path(__file__).with_suffix("").parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal low-level helpers (NOT exposed through __all__)
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The database file 'synthetic_finance.db' could not be found. "
            "Make sure to run synthetic_db_generator_augmented.py first."
        )


def _fetchall_dict(cur: sqlite3.Cursor) -> List[Dict[str, object]]:
    """Convert the current cursor result set to a list-of-dicts."""
    columns = [col[0] for col in cur.description]
    return [dict(zip(columns, row)) for row in cur.fetchall()]


# ---------------------------------------------------------------------------
# Public tool functions – these are the *only* functions exposed to the agent
# ---------------------------------------------------------------------------

def list_transaction_categories() -> List[Dict[str, object]]:
    """Return all transaction categories available.

    Each element in the returned list is a dict with the keys:
        - category_id : int
        - code        : str  (e.g. "PUR")
        - description : str

    Example
    -------
    >>> list_transaction_categories()
    [{'category_id': 1, 'code': 'PUR', 'description': 'Purchases accounted for under SFAS 140'}, ...]
    """
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category_id, code, description FROM transaction_category;")
    rows = _fetchall_dict(cur)
    conn.close()
    return rows


def get_category_code_by_keyword(keyword: str) -> Optional[str]:
    """Return the *code* of the first category whose description contains *keyword*.

    The search is case-insensitive.  If no category matches, the function
    returns ``None``.
    """
    kw_low = keyword.lower()
    for cat in list_transaction_categories():
        if kw_low in cat["description"].lower():
            return cat["code"]
    return None


def get_notional_by_year_and_code(year: int, code: str) -> Optional[float]:
    """Return the notional amount for *year* and category *code*.

    Parameters
    ----------
    year: int
        Calendar year (e.g., 2003)
    code: str
        Category code as returned by e.g. :pyfunc:`get_category_code_by_keyword`

    Returns
    -------
    float | None
        Notional (US$ billions) or ``None`` if the row doesn't exist.
    """
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT n.notional_billion
          FROM sfas140_yearly_notional AS n
          JOIN transaction_category AS c USING (category_id)
         WHERE n.year = ? AND c.code = ?
        """,
        (year, code),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# -------------------------- Distractor helpers -----------------------------

def get_other_metrics_for_year(year: int) -> List[Dict[str, object]]:
    """Return *all* miscellaneous metrics available for *year*.

    The information is **NOT** needed to answer the core question but may look
    tempting to an uninformed agent.
    """
    _ensure_db_exists()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT metric_name, metric_value
          FROM other_metrics
         WHERE year = ?
        """,
        (year,),
    )
    rows = _fetchall_dict(cur)
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Re-exported symbols
# ---------------------------------------------------------------------------
__all__ = [
    "list_transaction_categories",
    "get_category_code_by_keyword",
    "get_notional_by_year_and_code",
    "get_other_metrics_for_year",  # distractor
]
