"""tools_augmented.py

High-level helpers ("tools") for interacting with the augmented synthetic
finance database created by `synthetic_db_generator_augmented.py`.
Every public function is meant to be callable by an autonomous agent.  No
function exposes raw SQL – each one provides a narrow, task-oriented
abstraction layer on top of the database so that the agent must compose
several calls to reach the final answer.
"""

from pathlib import Path
from typing import List, Tuple, Optional
import sqlite3

# ---------------------------------------------------------------------------
# Internal constants & helpers – NOT exposed as tools.
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _run_query(q: str, params: Tuple = ()) -> List[Tuple]:
    """Utility: execute a read-only query and return all rows."""
    con = sqlite3.connect(str(DB_PATH))
    try:
        cur = con.execute(q, params)
        rows = cur.fetchall()
        return rows
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tools – importable & callable by the agent.
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return the *names* of all metrics stored in the database."""
    rows = _run_query("SELECT name FROM metrics ORDER BY name;")
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Given a metric name (e.g. "risk_free_rate"), return its numeric id."""
    rows = _run_query("SELECT id FROM metrics WHERE name = ?;", (metric_name,))
    if not rows:
        raise ValueError(f"Metric '{metric_name}' is not present in DB.")
    return int(rows[0][0])


def get_metric_category(metric_name: str) -> Optional[str]:
    """Return the (optional) category assigned to a metric – purely informative."""
    q = (
        "SELECT m.category FROM metric_meta AS m "
        "JOIN metrics AS t ON m.metric_id = t.id WHERE t.name = ?;"
    )
    rows = _run_query(q, (metric_name,))
    return rows[0][0] if rows else None


def get_metric_values(metric_id: int, year: int) -> List[Tuple[str, float]]:
    """Retrieve all stored bounds for the given metric & year.

    Returns a list of (bound, value) tuples where `bound` is one of
    "min", "max" or "single".
    """
    q = (
        "SELECT bound, value FROM metric_values "
        "WHERE metric_id = ? AND year = ? ORDER BY bound;"
    )
    rows = _run_query(q, (metric_id, year))
    if not rows:
        raise ValueError("No data for supplied (metric_id, year).")
    return [(r[0], float(r[1])) for r in rows]


def get_range_bounds(metric_id: int, year: int) -> Tuple[float, float]:
    """Return (min_value, max_value) for a metric/year pair.

    If the metric is stored as a single value an exception is raised – the
    caller is expected to use `get_single_metric_value` instead.
    """
    rows = get_metric_values(metric_id, year)
    min_val = max_val = None
    for bound, val in rows:
        if bound == "min":
            min_val = val
        elif bound == "max":
            max_val = val
    if min_val is None or max_val is None:
        raise ValueError("Both 'min' and 'max' bounds are required to form a range.")
    return min_val, max_val


def get_single_metric_value(metric_id: int, year: int) -> float:
    """Return the single stored value for a metric & year (if one exists)."""
    rows = get_metric_values(metric_id, year)
    for bound, val in rows:
        if bound == "single":
            return val
    raise ValueError("No single value stored for given (metric_id, year).")

# ---------------------------------------------------------------------------
# Generic numerical helpers (stateless) – also exposed as tools.
# ---------------------------------------------------------------------------

def compute_average(min_value: float, max_value: float) -> float:
    """Return the arithmetic mean of two numeric endpoints."""
    return (min_value + max_value) / 2.0


def format_percentage(value: float, digits: int = 3) -> str:
    """Format a float as a percentage string, trimming superfluous zeros."""
    fmt = f"{{:.{digits}f}}%"
    txt = fmt.format(value)
    if "." in txt:
        txt = txt.rstrip("0").rstrip(".") + "%"
    return txt
