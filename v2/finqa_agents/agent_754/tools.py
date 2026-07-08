import os
import sqlite3
from typing import List, Dict, Tuple

"""
This module exposes a handful of human-readable tools that wrap the
underlying SQLite database created by `synthetic_db_generator.py`.
Each tool is intended to be small and composable so that an agent must
combine them (multi-hop) to arrive at the final answer.

IMPORTANT:  Every tool opens a fresh read-only connection to the database
file named in the `SYNTHETIC_FINANCE_DB` environment variable, defaulting
to "synthetic_finance.db" if the variable is not set.  This keeps the
interface stateless and side-effect free.
"""

###############################################################################
# Helper – internal, NOT exported as a tool                                  #
###############################################################################

def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    db_path = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")
    # Opening in read-only mode protects the DB from accidental writes.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

###############################################################################
# Tools                                                                       #
###############################################################################

def list_available_metrics() -> List[str]:
    """Return the list of all metric names that exist in the database.

    Example usage:
        >>> list_available_metrics()
        ["proceeds_from_sales_of_property_and_equipment", "cash_from_ops", ...]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM financial_metrics ORDER BY name")
        return [row[0] for row in cur.fetchall()]

def get_metric_id(metric_name: str) -> int:
    """Translate a human readable metric name into its internal numeric id.

    If the metric does not exist, the function raises a ValueError.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM financial_metrics WHERE name = ?", (metric_name,))
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"Metric '{metric_name}' does not exist in the database")
        return res[0]

def get_metric_value_for_year(metric_id: int, year: int) -> float:
    """Fetch a single numeric value for the given metric id and calendar year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM financial_values
            WHERE metric_id = ? AND year = ?
            """,
            (metric_id, year),
        )
        res = cur.fetchone()
        if res is None:
            raise ValueError(f"No value found for metric_id={metric_id}, year={year}")
        return res[0]

def compute_average(numbers: List[float], round_to: int = 2) -> float:
    """Return the arithmetic mean of a list of floats, rounded to `round_to` decimals."""
    if not numbers:
        raise ValueError("List of numbers is empty; cannot compute average")
    return round(sum(numbers) / len(numbers), round_to)

def get_year_range(start_year: int, end_year: int) -> List[int]:
    """Utility tool that simply returns an inclusive list of years.

    This exists purely to force the agent to think in one more hop – instead of
    hard-coding [2015, 2016, 2017] it can generate the range programmatically.
    """
    if start_year > end_year:
        raise ValueError("start_year must be <= end_year")
    return list(range(start_year, end_year + 1))

###############################################################################
# (Optional) Distraction tool                                                 #
###############################################################################

def get_cash_from_operations_for_year(year: int) -> float:
    """Return the cash provided by operating activities for a given year.

    This metric is NOT required to answer the current question but is
    available in the database to potentially lure naïve agents into
    unnecessary branches of reasoning.
    """
    metric_name = "cash_provided_by_operating_activities"
    metric_id = get_metric_id(metric_name)
    return get_metric_value_for_year(metric_id, year)

__all__ = [
    "list_available_metrics",
    "get_metric_id",
    "get_metric_value_for_year",
    "compute_average",
    "get_year_range",
    "get_cash_from_operations_for_year",
]