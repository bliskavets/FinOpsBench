import sqlite3
from typing import List, Optional

"""
Augmented toolkit to navigate the synthetic_finance.db database that was
populated by *synthetic_db_generator_augmented.py*.

All helpers expose business-oriented capabilities instead of raw SQL in order
to encourage tool-calling agents to chain multiple steps.

Design philosophy
=================
1. Make the correct path require at least **three** calls:
   a. Resolve a human-readable ownership category (e.g. "unconsolidated") into
      an internal surrogate key (category_id).
   b. Retrieve the *units* metric for that **id** and a concrete *year*.
   c. Use an arithmetic helper to convert the two raw numbers into a formatted
      percentage string.

2. Introduce additional, potentially distracting, helpers so that heuristic
   approaches must still decide which combination leads to the answer.
"""

DB_PATH = "synthetic_finance.db"  # default location; callers may monkey-patch

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[int]:
    """Run *query* (expected to return exactly one row) and return the first
    column.  If no row is found, *None* is returned.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


def _fetch_column(query: str, params: tuple) -> List[int]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools that an agent can invoke
# ---------------------------------------------------------------------------

def get_category_id_by_name(category_name: str) -> Optional[int]:
    """Translate a human-readable *category_name* (case-insensitive) into the
    surrogate *category_id* used inside the database.

    Returns None when the category does not exist.
    """
    return _fetch_single_value(
        "SELECT id FROM ownership_categories WHERE lower(name) = lower(?)",
        (category_name,),
    )


def get_metric_value(category_id: int, metric: str, year: int) -> Optional[int]:
    """Fetch *value* from *category_metrics* given a numeric *category_id*, the
    desired *metric* (e.g. "units" or "communities"), and the *year*.

    Returns None if the tuple is not present.
    """
    return _fetch_single_value(
        """
        SELECT value FROM category_metrics
         WHERE category_id = ? AND lower(metric) = lower(?) AND year = ?
        """,
        (category_id, metric, year),
    )


# Convenience wrappers (may be useful yet are not strictly required)
# -------------------------------------------------------------------

def list_available_years_for_category(category_name: str) -> List[int]:
    """Return a sorted list of years for which any metric exists for the given
    *category_name*.  Primarily serves as additional context and potential
    distractor for agents.
    """
    category_id = get_category_id_by_name(category_name)
    if category_id is None:
        return []
    years = _fetch_column(
        "SELECT DISTINCT year FROM category_metrics WHERE category_id = ?",
        (category_id,),
    )
    return sorted(years)


def list_all_category_names() -> List[str]:
    """Return all ownership category names present in the database in
    alphabetical order.  Added as potential branching path for agents."""
    return _fetch_column("SELECT name FROM ownership_categories ORDER BY name", tuple())


def compute_percentage(numerator: int, denominator: int, decimals: int = 2) -> str:
    """Utility to convert *numerator / denominator* into a percentage string
    rounded to the requested number of *decimals* places.  Example return
    value: "12.34%".
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero while calculating percentage.")
    pct = numerator * 100.0 / denominator
    return f"{pct:.{decimals}f}%"
