import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # Default path. Overwrite by calling set_db_path()

def set_db_path(path: str):
    """Point the tools to a different SQLite database file (used by the test-harness)."""
    global DB_PATH
    DB_PATH = path

# ---------------------------------------------------------------------------
# Low-level DB helper (not exposed as a tool).
# ---------------------------------------------------------------------------

def _fetchone(query: str, params: Tuple) -> Tuple:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row

# ---------------------------------------------------------------------------
# Exposed Tools
# ---------------------------------------------------------------------------

def get_tdr_amount_for_category_and_year(category: str, year: int) -> float:
    """Return the recorded amount (in millions) for a given TDR category and year.

    Example usage:
        >>> get_tdr_amount_for_category_and_year('nonperforming', 2013)
        1511.0
    """
    row = _fetchone(
        "SELECT amount_mn FROM tdr_summary WHERE LOWER(category)=LOWER(?) AND year=?;",
        (category, year),
    )
    if row is None:
        raise ValueError(f"No data for category={category} year={year}")
    return float(row[0])

def available_tdr_categories() -> List[str]:
    """Return the full list of distinct TDR categories present in the database."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute("SELECT DISTINCT category FROM tdr_summary ORDER BY category ASC;")
        categories = [r[0] for r in cur.fetchall()]
    return categories

def compute_absolute_change(category: str, from_year: int, to_year: int) -> float:
    """Helper tool that returns the absolute change (|to_year-from_year|) in millions
    for the specified TDR category.

    This wraps two calls to get_tdr_amount_for_category_and_year under the hood so the
    agent can obtain the delta directly if desired.
    """
    amt_from = get_tdr_amount_for_category_and_year(category, from_year)
    amt_to = get_tdr_amount_for_category_and_year(category, to_year)
    return abs(amt_to - amt_from)
