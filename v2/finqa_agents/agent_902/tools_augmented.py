import sqlite3
from pathlib import Path
from typing import List, Union

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _ensure_db_exists() -> None:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH.resolve()} – did you run the augmented DB generator?"
        )


def _fetchall(query: str, params: tuple = ()) -> List[sqlite3.Row]:
    _ensure_db_exists()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: tuple = ()) -> sqlite3.Row:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("No rows returned for the given parameters")
    return rows[0]

# ---------------------------------------------------------------------------
# Public tools (exported via __all__)
# ---------------------------------------------------------------------------

def list_plan_categories_by_status(approval_status: str) -> List[str]:
    """Return all plan category names that match a given approval_status.

    Parameters
    ----------
    approval_status : str
        Expected values are "approved", "not approved", or "terminated".
    """
    query = """
        SELECT plan_category
        FROM plan_categories
        WHERE approval_status = ?
        ORDER BY plan_category
    """
    rows = _fetchall(query, (approval_status.lower(),))
    return [row["plan_category"] for row in rows]


def get_metric_value(plan_category: str, fiscal_year: int, metric_name: str) -> Union[int, float]:
    """Fetch a single metric for a plan category & fiscal year.

    For the task at hand the metrics of interest are:
        • shares_to_be_issued
        • securities_remaining
        • weighted_avg_exercise_price (distractor)

    The function returns *int* for share counts and *float* for prices.
    """
    query = """
        SELECT pm.metric_value
        FROM plan_metrics pm
        JOIN plan_categories pc ON pc.id = pm.plan_category_id
        WHERE pc.plan_category = ?
          AND pm.fiscal_year   = ?
          AND pm.metric_name   = ?
    """
    row = _fetchone(query, (plan_category, fiscal_year, metric_name))
    value = row["metric_value"]
    # Cast counts to int while leaving prices as float
    if metric_name in ("shares_to_be_issued", "securities_remaining"):
        return int(value)
    return float(value)


def add_numbers(first: Union[int, float], second: Union[int, float]) -> Union[int, float]:
    """Return the arithmetic sum of two numbers."""
    return first + second


def subtract_numbers(minuend: Union[int, float], subtrahend: Union[int, float]) -> Union[int, float]:
    """A distractor tool that subtracts *subtrahend* from *minuend*."""
    return minuend - subtrahend

__all__ = [
    "list_plan_categories_by_status",
    "get_metric_value",
    "add_numbers",
    "subtract_numbers",
]