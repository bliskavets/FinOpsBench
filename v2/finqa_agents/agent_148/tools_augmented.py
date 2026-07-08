"""tools_augmented.py

A richer set of abstractions built on top of the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.
All functions are designed as *tools* that can be called by an agent.
Only high-level, domain‐meaningful helpers are exposed – there is no raw SQL
access.  Some tools are essential for solving the task, others are purely
informational or even misleading in the context of the current question to add
challenge.
"""

from typing import List, Tuple
import sqlite3

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools – they do not show up in __all__)
# ---------------------------------------------------------------------------

def _connect(db_path: str = DB_PATH):
    """Get a read-only SQLite connection (foreign keys enforced)."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _get_metric_id(metric_name: str, cur) -> int:
    row = cur.execute(
        "SELECT metric_id FROM metrics WHERE name = ?;", (metric_name,)
    ).fetchone()
    if row is None:
        raise ValueError(f"Metric '{metric_name}' not found in DB.")
    return int(row[0])


def _get_year_id(year: str, cur) -> int:
    row = cur.execute("SELECT year_id FROM years WHERE year = ?;", (year,)).fetchone()
    if row is None:
        raise ValueError(f"Year '{year}' missing in DB.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Main task-relevant tools
# ---------------------------------------------------------------------------

def get_metric_value(year: str, metric_name: str, db_path: str = DB_PATH) -> float:
    """Return the recorded *value* for `metric_name` in the specified `year`.

    Example:  >>> get_metric_value("2010", "net_revenue")  # -> 540.2
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        y_id = _get_year_id(year, cur)
        m_id = _get_metric_id(metric_name, cur)
        row = cur.execute(
            """
            SELECT value FROM financial_metric_values
            WHERE year_id = ? AND metric_id = ?;
            """,
            (y_id, m_id),
        ).fetchone()
        if row is None:
            raise ValueError(
                f"No value recorded for metric '{metric_name}' in year {year}."
            )
        return float(row[0])


def compute_absolute_growth(start_year: str, end_year: str, metric_name: str,
                            db_path: str = DB_PATH) -> float:
    """Compute *absolute* growth for `metric_name` between two years.

    Growth = value(end_year) − value(start_year)
    """
    start_val = get_metric_value(start_year, metric_name, db_path)
    end_val = get_metric_value(end_year, metric_name, db_path)
    return end_val - start_val


def get_yoy_variance(metric_name: str, db_path: str = DB_PATH) -> float:
    """Return the *Year-over-Year* variance amount for the supplied metric.

    Example:  >>> get_yoy_variance("net_wholesale_revenue")  # -> 27.7
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        m_id = _get_metric_id(metric_name, cur)
        # `var_type_id` 1 corresponds to YoY by construction of the DB.
        row = cur.execute(
            """
            SELECT amount FROM variance_summary
            WHERE metric_id = ? AND var_type_id = 1;
            """,
            (m_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"YoY variance for metric '{metric_name}' missing.")
        return float(row[0])


def calculate_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Format `part` as a percentage of `whole`, rounded to `precision` decimals.

    Returns a *string* ending with "%" (e.g. "50.3%"), ready for display.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage with denominator 0.")
    pct = (part / whole) * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not required for the correct answer)
# ---------------------------------------------------------------------------

def list_all_metrics(db_path: str = DB_PATH) -> List[str]:
    """Return names of *all* metrics present in the database."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        rows = cur.execute("SELECT name FROM metrics ORDER BY name;").fetchall()
        return [r[0] for r in rows]


def get_quarterly_variance(metric_name: str, db_path: str = DB_PATH) -> float:
    """Return the *Quarter-over-Quarter* variance amount for the metric.

    Note: This is **not** useful for the current question (YoY analysis)."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        m_id = _get_metric_id(metric_name, cur)
        # var_type_id 2 is defined as QoQ in generator
        row = cur.execute(
            "SELECT amount FROM variance_summary WHERE metric_id = ? AND var_type_id = 2;",
            (m_id,),
        ).fetchone()
        if row is None:
            raise ValueError("QoQ variance not found for metric.")
        return float(row[0])


def get_variance_breakdown(metric_name: str, db_path: str = DB_PATH) -> List[Tuple[str, float]]:
    """Return a list of (component, amount) tuples that explain the variance.

    This detailed breakdown can be interesting but is *irrelevant* for computing
    the high-level percentage asked in the task.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        m_id = _get_metric_id(metric_name, cur)
        rows = cur.execute(
            "SELECT component, amount FROM variance_breakdown WHERE metric_id = ?;",
            (m_id,),
        ).fetchall()
        return [(r[0], float(r[1])) for r in rows]

# What gets imported when using:  from tools_augmented import *
__all__ = [
    "get_metric_value",
    "compute_absolute_growth",
    "get_yoy_variance",
    "calculate_percentage",
    "list_all_metrics",
    "get_quarterly_variance",
    "get_variance_breakdown",
]