import sqlite3
from typing import List, Optional
import os

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

############################
# Low-level DB interaction #
############################

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a SELECT returning a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return None if row is None else row[0]

############################
# Public tool definitions  #
############################

def get_financial_metric_value(year: int, metric: str) -> float:
    """
    Return the numeric amount (absolute dollar value) that the company reported for
    a given financial *metric* in a specific *year*.

    Example usage:
    >>> get_financial_metric_value(2002, "impairment_adjustment")
    9379.0
    """
    value = _fetch_one(
        "SELECT value FROM financial_metrics WHERE year = ? AND metric = ?;",
        (year, metric),
    )
    if value is None:
        raise ValueError(f"No value found for metric '{metric}' in year {year}.")
    return value

def list_available_metrics() -> List[str]:
    """
    Return a list of all distinct financial metrics stored in the database.
    This can help an agent discover what metrics exist before querying for a
    specific one.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute("SELECT DISTINCT metric FROM financial_metrics;")
        metrics = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return metrics

def list_years_for_metric(metric: str) -> List[int]:
    """
    Provide the years for which a particular *metric* is available. Useful when
    an agent needs to know the valid year options before requesting a value.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT year FROM financial_metrics WHERE metric = ? ORDER BY year;",
            (metric,),
        )
        years = [row[0] for row in cur.fetchall()]
    finally:
        conn.close()
    return years
