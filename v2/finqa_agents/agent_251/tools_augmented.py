"""
tools_augmented.py
===================
A richer set of helper functions ("tools") that sit on top of the augmented
SQLite database produced by *synthetic_db_generator_augmented.py*.

Design goals
------------
1.  Preserve a clear, multi-hop path to the critical information – the number
    of *Restricted* shares excluded for 2015 and 2016 – while **not** giving
    it away in a single function call.
2.  Provide extra, largely irrelevant helpers to enlarge the action space and
    tempt less robust agents down unproductive paths.
3.  Keep all functions single-purpose and human-readable so that a reasoning
    agent can compose them.

Core (required) trajectory
--------------------------
step A ->   year_id = get_year_id(2015)
step B ->   cat_id  = get_category_id("Restricted")
step C ->   val_15  = get_excluded_shares_million(year_id, cat_id)
            (repeat for 2016)
step D ->   delta   = compute_absolute_difference(val_16, val_15)
"""

import sqlite3
from typing import List, Optional, Tuple
import random

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal utility
# ---------------------------------------------------------------------------

def _get_connection(path: str = DB_PATH):
    """Return a *new* sqlite3 connection (caller must close or use contextlib)."""
    return sqlite3.connect(path)

# ---------------------------------------------------------------------------
# Primary tools – sufficient to reach the answer in multiple hops
# ---------------------------------------------------------------------------

def get_year_id(year: int, db_path: str = DB_PATH) -> Optional[int]:
    """Given a calendar *year* return its surrogate *id* from *fiscal_years*."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM fiscal_years WHERE year = ?;", (year,))
        row = cur.fetchone()
        return None if row is None else row[0]


def get_category_id(category_name: str, db_path: str = DB_PATH) -> Optional[int]:
    """Translate a human-readable share *category_name* to its integer id."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM share_categories WHERE category_name = ?;",
            (category_name,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_excluded_shares_million(year_id: int, category_id: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return *excluded_shares_million* from *exclusions* for the ids supplied."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT excluded_shares_million
              FROM exclusions
             WHERE year_id = ? AND category_id = ?;
            """,
            (year_id, category_id),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def compute_absolute_difference(value_a: float, value_b: float) -> float:
    """Return |value_a – value_b| rounded to 1 decimal place."""
    if value_a is None or value_b is None:
        raise ValueError("Both operands must be numeric and non-None.")
    return round(abs(value_a - value_b), 1)

# ---------------------------------------------------------------------------
# Distraction / supplementary helpers (NOT needed to solve the task)
# ---------------------------------------------------------------------------

def list_all_years(db_path: str = DB_PATH) -> List[int]:
    """List every *year* stored in *fiscal_years* (ordered ascending)."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM fiscal_years ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def list_categories(db_path: str = DB_PATH) -> List[str]:
    """Return all share category names sorted alphabetically."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM share_categories ORDER BY category_name;")
        return [row[0] for row in cur.fetchall()]


def sample_random_exclusion_note(db_path: str = DB_PATH) -> Optional[str]:
    """Pick a random note from *exclusions_meta* – purely cosmetic."""
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT note FROM exclusions_meta;")
        notes = [row[0] for row in cur.fetchall()]
        return None if not notes else random.choice(notes)


def get_exclusion_record(year: int, category_name: str, db_path: str = DB_PATH) -> Optional[Tuple[int, str, float]]:
    """
    Convenience wrapper that combines several primitive steps: returns a tuple
    (year, category_name, excluded_shares_million) or *None* if not found.
    This helper is **not** required for the canonical plan but may reduce
    reasoning depth for some agents.
    """
    yid = get_year_id(year, db_path)
    cid = get_category_id(category_name, db_path)
    if yid is None or cid is None:
        return None
    val = get_excluded_shares_million(yid, cid, db_path)
    if val is None:
        return None
    return (year, category_name, val)
