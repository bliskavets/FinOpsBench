import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

#######################################################################
# Internal helper (not intended to be used directly by the agent)
#######################################################################

def _query_metric(metric_name: str) -> Optional[float]:
    """Low-level helper that fetches a metric value from the database.

    Parameters
    ----------
    metric_name: str
        The name of the metric exactly as it appears in the DB.

    Returns
    -------
    float | None
        The numeric value of the metric, or None if not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT metric_value FROM finance_metrics WHERE metric_name = ? LIMIT 1;",
        (metric_name,),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None

#######################################################################
# Public tools that an agent can call.  Each function contains a clear
# docstring so the agent understands its purpose.
#######################################################################

def fetch_finance_metric(metric_name: str) -> float:
    """Retrieve the numeric value for an arbitrary financial metric.

    Usage example:
        >>> fetch_finance_metric("goodwill")
        14722.0

    Parameters
    ----------
    metric_name: str
        The exact name of the metric to retrieve (case-insensitive match is
        applied internally).
    """
    value = _query_metric(metric_name.lower())
    if value is None:
        raise ValueError(f"Metric '{metric_name}' not found in the finance database.")
    return value


def get_total_real_estate_investments() -> float:
    """Return the amount classified as total real estate investments (numeric)."""
    value = _query_metric("total real estate investments")
    if value is None:
        raise RuntimeError("Total real estate investments metric missing in DB.")
    return value


def get_total_assets_acquired() -> float:
    """Return the total assets acquired figure (numeric)."""
    value = _query_metric("total assets acquired")
    if value is None:
        raise RuntimeError("Total assets acquired metric missing in DB.")
    return value


def calculate_ratio(numerator: float, denominator: float) -> float:
    """Compute a ratio expressed as a percentage (not rounded).

    Example:
        >>> calculate_ratio(50, 200)
        25.0
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating ratio.")
    return (numerator / denominator) * 100


def round_to_one_decimal(value: float) -> float:
    """Round a floating-point number to one decimal place (standard rounding)."""
    return round(value, 1)
