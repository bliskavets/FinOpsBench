import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_float(query: str, params: tuple) -> float:
    """Internal helper that executes *query* and returns the single float result.

    This helper is **not** intended to be exposed as a tool.  It simply wraps the
    repetitive boiler-plate needed for SQLite access and basic error-checking.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested value not found in synthetic_finance.db")
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------------------------

def get_financial_metric_value(metric_name: str, fiscal_year: int) -> float:
    """Retrieve the *value* for a given *metric_name* and *fiscal_year*.

    Example:
        >>> get_financial_metric_value("DSO", 2015)
        48.0
    """
    query = """
        SELECT value
          FROM financial_metrics
         WHERE metric_name = ? AND fiscal_year = ?
    """
    return _fetch_single_float(query, (metric_name.upper(), fiscal_year))


def get_days_of_sales_outstanding(year: int) -> float:
    """Return the Days of Sales Outstanding (DSO) for the specified *year*."""
    return get_financial_metric_value("DSO", year)


def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float], decimals: int = 1) -> str:
    """Calculate the percentage change from *old_value* to *new_value*.

    The result is rounded to *decimals* decimal places and returned **as a
    string** that includes the percent sign, e.g., "14.3%".
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when calculating percent change.")
    percent_change = (float(new_value) - float(old_value)) / float(old_value) * 100.0
    rounded = round(percent_change, decimals)
    return f"{rounded}%"