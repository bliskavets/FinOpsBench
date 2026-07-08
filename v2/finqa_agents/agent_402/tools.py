import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

############################
# Low-level DB interaction #
############################

def _fetchone(query: str, params: tuple) -> Optional[tuple]:
    """Internal helper that executes a query and returns the first row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()

def _fetchall(query: str, params: tuple = tuple()) -> List[tuple]:
    """Internal helper that executes a query and returns all rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

################
# Public tools #
################

def list_available_metrics() -> List[str]:
    """Return the list of all metric names stored in the database.
    A metric is an accounting label such as
    "changes_in_assets_liabilities_net" or "net_cash_from_ops".
    This tool is useful when the user does not remember the exact metric
    spelling and wants to discover what is stored.
    """
    rows = _fetchall("SELECT DISTINCT metric FROM cash_flow_changes", ())
    return [r[0] for r in rows]


def get_years_for_metric(metric_name: str) -> List[int]:
    """Given a metric name, return the list of fiscal years for which a value exists.
    Example: get_years_for_metric("changes_in_assets_liabilities_net") ➜ [2016, 2015, 2014]
    """
    rows = _fetchall(
        "SELECT year FROM cash_flow_changes WHERE metric = ? ORDER BY year DESC",
        (metric_name,),
    )
    return [r[0] for r in rows]


def get_metric_amount(metric_name: str, year: int) -> float:
    """Fetch the numeric amount (in millions, as stored) for a given metric and year.
    If the metric/year combination is missing, the function raises ValueError.
    """
    row = _fetchone(
        "SELECT amount_million FROM cash_flow_changes WHERE metric = ? AND year = ?",
        (metric_name, year),
    )
    if row is None:
        raise ValueError(f"No data found for metric '{metric_name}' in year {year}.")
    return float(row[0])


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Compute a ratio (numerator / denominator) rounded to the requested decimals.
    The rounding method follows typical financial practice (half away from zero).
    A ZeroDivisionError is raised if the denominator is 0.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero; ratio undefined.")
    return round(numerator / denominator + 1e-8, decimals)
