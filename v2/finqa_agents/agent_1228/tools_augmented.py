import sqlite3
from functools import lru_cache
from typing import List, Tuple

"""
Augmented toolset that provides several abstractions on top of the richer
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.

All functions purposely expose just enough information to let an agent solve the
question in multiple steps, while also including extra utilities that might act
as distractors.
"""

DB_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Low-level helpers (kept private)
# ---------------------------------------------------------------------------
@lru_cache(maxsize=None)
def _get_connection() -> sqlite3.Connection:
    """Return a cached SQLite connection to the synthetic DB."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _single_val(cur) -> int:
    row = cur.fetchone()
    if row is None:
        raise ValueError("No data returned from query that was expected to yield a single value.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_share_categories() -> List[str]:
    """Return the full set of share category names available in the database."""
    conn = _get_connection()
    cur = conn.execute("SELECT category_name FROM share_categories ORDER BY category_name ASC")
    return [r[0] for r in cur.fetchall()]


def get_category_id(category_name: str) -> int:
    """
    Map a human-readable category name to its numeric `category_id`.

    Parameters
    ----------
    category_name : str
        Exact text description of the share category (case insensitive).

    Returns
    -------
    int
        The primary-key identifier for that category.
    """
    conn = _get_connection()
    cur = conn.execute(
        """SELECT category_id FROM share_categories WHERE LOWER(category_name) = LOWER(?)""",
        (category_name,),
    )
    return _single_val(cur)


def fetch_year_end_balance(category_id: int, year: int) -> int:
    """
    Retrieve December-31 end-of-year balance (in thousands of shares) for a
    given `category_id` and calendar `year`.
    """
    conn = _get_connection()
    cur = conn.execute(
        """
        SELECT end_balance_thousands
        FROM share_balances
        WHERE category_id = ? AND year = ?
        """,
        (category_id, year),
    )
    return _single_val(cur)


def compute_balance_change(category_name: str, start_year: int, end_year: int) -> int:
    """
    Convenience helper that chains `get_category_id` and `fetch_year_end_balance`
    to derive the net change for a named category across two years.
    """
    cat_id = get_category_id(category_name)
    start_val = fetch_year_end_balance(cat_id, start_year)
    end_val = fetch_year_end_balance(cat_id, end_year)
    return end_val - start_val


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required for the correct plan)
# ---------------------------------------------------------------------------

def total_granted_shares_for_year(category_name: str, year: int) -> int:
    """
    Return the total shares (thousands) granted during a given `year` for the
    specified category. This leverages the `share_movements` table.

    NOTE: These figures are random synthetic noise and are *not* required to
    answer the main question but are included to increase environment
    complexity.
    """
    conn = _get_connection()
    cat_id = get_category_id(category_name)
    cur = conn.execute(
        """
        SELECT COALESCE(SUM(granted_thousands), 0) AS total
        FROM share_movements
        WHERE category_id = ? AND substr(movement_month, 1, 4) = ?
        """,
        (cat_id, str(year)),
    )
    return _single_val(cur)


def list_years_available() -> List[int]:
    """Return a sorted list of all calendar years present in the DB."""
    conn = _get_connection()
    cur = conn.execute("SELECT year FROM calendar_years ORDER BY year")
    return [r[0] for r in cur.fetchall()]
