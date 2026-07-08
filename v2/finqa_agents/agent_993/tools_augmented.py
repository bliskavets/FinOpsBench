import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Default database path used throughout the benchmark

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by an agent directly)
# ---------------------------------------------------------------------------

def _connect():
    """Return a new connection to the SQLite database (read-only style)."""
    # SQLite does not have a hard read-only flag for local files, but we
    # purposefully keep the scope of operations to SELECT to ensure safety.
    return sqlite3.connect(DB_PATH)


def _fetch_single(cur: sqlite3.Cursor):
    row = cur.fetchone()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# Reference-discovery tools  (help an agent understand what data exist)
# ---------------------------------------------------------------------------

def list_liability_categories() -> List[str]:
    """
    Return every liability category available in the database.  Useful for
    discovery; many categories are *not* relevant to the final answer.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT name FROM liability_categories ORDER BY name;")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def list_liability_metrics() -> List[str]:
    """Return the set of metric names (e.g., beginning_of_year, end_of_year)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT metric_name FROM liability_metrics ORDER BY metric_name;")
    metrics = [row[0] for row in cur.fetchall()]
    conn.close()
    return metrics


def get_available_years() -> List[int]:
    """Return calendar years for which *any* liability data exist."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT calendar_year FROM years ORDER BY calendar_year;")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

# ---------------------------------------------------------------------------
# Targeted retrieval tools (they expose business-level concepts)
# ---------------------------------------------------------------------------

def get_liability_amount(year: int, category: str, metric: str) -> float:
    """
    Retrieve the monetary amount (in millions of U.S. dollars) for a given
    calendar `year`, `category`, and `metric`.

    Example usage:  get_liability_amount(2018, "sales_return_rebate_discount", "end_of_year")
    """
    conn = _connect()
    cur = conn.cursor()

    cur.execute("SELECT id FROM years WHERE calendar_year = ?;", (year,))
    year_id = _fetch_single(cur)
    if year_id is None:
        conn.close()
        raise ValueError(f"Year {year} not present in reference table.")

    cur.execute("SELECT id FROM liability_categories WHERE name = ?;", (category,))
    category_id = _fetch_single(cur)
    if category_id is None:
        conn.close()
        raise ValueError(f"Liability category '{category}' not found.")

    cur.execute("SELECT id FROM liability_metrics WHERE metric_name = ?;", (metric,))
    metric_id = _fetch_single(cur)
    if metric_id is None:
        conn.close()
        raise ValueError(f"Metric '{metric}' not defined.")

    cur.execute(
        """
            SELECT amount_millions
            FROM liability_amounts
            WHERE year_id = ? AND category_id = ? AND metric_id = ?;
        """,
        (year_id, category_id, metric_id),
    )
    amount = _fetch_single(cur)
    conn.close()

    if amount is None:
        raise ValueError(
            f"No liability amount found for year={year}, category={category}, metric={metric}."
        )
    return amount

# ---------------------------------------------------------------------------
# Aggregation / distraction helpers (may lead an unwary agent astray)
# ---------------------------------------------------------------------------

def get_total_liability_for_year(year: int) -> float:
    """
    Return the *sum* of liability amounts across *all* categories & metrics for
    the specified year.  This information is *not* needed to answer the core
    question but is exposed to increase the reasoning search space.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT id FROM years WHERE calendar_year = ?;", (year,))
    year_id = _fetch_single(cur)
    if year_id is None:
        conn.close()
        raise ValueError(f"Year {year} not in database.")

    cur.execute(
        """
        SELECT SUM(amount_millions)
        FROM liability_amounts
        WHERE year_id = ?;
        """,
        (year_id,),
    )
    total = _fetch_single(cur)
    conn.close()
    return float(total or 0.0)


def get_category_breakdown_for_year(year: int) -> Dict[str, float]:
    """
    For the provided `year`, return a mapping from liability category name to the
    *aggregate* amount across all metrics.  This tool is, again, extraneous to
    the official evaluation but mimics real-world analytics surfaces.
    """
    conn = _connect()
    cur = conn.cursor()

    # Resolve year ID first
    cur.execute("SELECT id FROM years WHERE calendar_year = ?;", (year,))
    year_id = _fetch_single(cur)
    if year_id is None:
        conn.close()
        raise ValueError(f"Year {year} missing in database.")

    # Query breakdown
    cur.execute(
        """
        SELECT lc.name, SUM(la.amount_millions)
        FROM liability_amounts la
        JOIN liability_categories lc ON la.category_id = lc.id
        WHERE la.year_id = ?
        GROUP BY lc.name;
        """,
        (year_id,),
    )
    breakdown = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return breakdown

# ---------------------------------------------------------------------------
# Pure-python numerical helpers (independent of the DB)
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from old_value to new_value."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    return (new_value - old_value) / old_value * 100.0


def round_to_whole_percent(pct: float) -> int:
    """Round a percentage (float) to the nearest whole integer percent."""
    return int(round(pct))
