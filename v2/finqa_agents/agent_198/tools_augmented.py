import sqlite3
from typing import List, Dict, Any, Optional

"""
Augmented tools that provide controlled access to the synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The design purpose is to force an agent to chain several calls in order to
arrive at the final answer.  Therefore, we expose small, single-purpose
functions rather than a single all-powerful query interface.  A few additional
helpers that are not relevant to the task are also provided to act as
potential distractors.
"""

DB_PATH = "synthetic_finance.db"


def _execute_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper that executes the given SQL query and returns rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# -----------------------  Core discovery helpers  ----------------------- #

def list_categories() -> List[str]:
    """Return the list of high-level categories stored in the database."""
    rows = _execute_query("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def get_metrics_by_category(category_name: str) -> List[str]:
    """Return all metric names that belong to the supplied category."""
    rows = _execute_query(
        """
        SELECT m.name
        FROM metrics AS m
        JOIN categories AS c ON m.category_id = c.id
        WHERE c.name = ?
        ORDER BY m.name;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def search_metrics(keyword: str) -> List[str]:
    """Case-insensitive search for metrics whose name contains the keyword."""
    pattern = f"%{keyword.lower()}%"
    rows = _execute_query(
        """
        SELECT name FROM metrics
        WHERE LOWER(name) LIKE ?
        ORDER BY name;
        """,
        (pattern,),
    )
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> Optional[int]:
    """Return the internal ID for a metric name, or None if not found."""
    rows = _execute_query("SELECT id FROM metrics WHERE name = ? LIMIT 1;", (metric_name,))
    return rows[0][0] if rows else None


# --------------------------  Data retrieval  ---------------------------- #

def list_available_years() -> List[int]:
    """Return all years for which data exists in the DB (ascending order)."""
    rows = _execute_query("SELECT DISTINCT year FROM years ORDER BY year;")
    return [r[0] for r in rows]


def get_metric_amount(metric_name: str, year: int) -> Optional[int]:
    """Return the amount (in millions of USD) for the given metric & year.

    If either the metric or year is missing, the function returns None.
    """
    metric_id = get_metric_id(metric_name)
    if metric_id is None:
        return None
    rows = _execute_query(
        """
        SELECT ma.amount_mn
        FROM metric_amounts AS ma
        JOIN years         AS y  ON ma.year_id   = y.id
        WHERE ma.metric_id = ? AND y.year = ?
        LIMIT 1;
        """,
        (metric_id, year),
    )
    return rows[0][0] if rows else None


# -----------------------------  Noise  ---------------------------------- #

def get_year_note(year: int) -> Optional[str]:
    """Return the textual note associated with a year (may be None)."""
    rows = _execute_query("SELECT notes FROM years WHERE year = ?;", (year,))
    return rows[0][0] if rows else None


def get_quarterly_breakdown(metric_name: str, fiscal_year: int) -> List[Dict[str, Any]]:
    """Return Q1-Q4 breakdown for a metric in a given fiscal year.

    This information is *not* needed for the main task, but is provided to
    increase environmental richness.
    """
    metric_id = get_metric_id(metric_name)
    if metric_id is None:
        return []
    rows = _execute_query(
        """
        SELECT quarter, amount_mn
        FROM quarterly_breakdown
        WHERE metric_id = ? AND fiscal_year = ?
        ORDER BY quarter;
        """,
        (metric_id, fiscal_year),
    )
    return [{"quarter": q, "amount_mn": amt} for q, amt in rows]


def list_all_metrics() -> List[str]:
    """Return every metric name in the DB (useful but can overwhelm)."""
    rows = _execute_query("SELECT name FROM metrics ORDER BY name;")
    return [r[0] for r in rows]
