import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location used by generator

###############################################################################
# Helper utilities ( *not* intended to be called by the agent directly )
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a SQL query expected to return a single
    numeric value. Returns ``None`` if the query yields no rows.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])
    finally:
        conn.close()

###############################################################################
# Public tools – these will be exposed to the agent
###############################################################################

def get_revenue_for_year(year: int) -> float:
    """
    Retrieve the company revenue (in millions USD) for a given fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. 2014).

    Returns:
        Revenue amount as a float.  If the year is not present in the database,
        ``None`` is returned.
    """
    query = """
        SELECT amount FROM financials
        WHERE metric = 'revenue' AND year = ?
    """
    return _fetch_single_value(query, (year,))


def calculate_percentage_growth(new_value: float, old_value: float) -> float:
    """
    Calculate the percentage growth between two numeric values.

    The formula used is:  (new_value - old_value) / old_value * 100

    Args:
        new_value: The more recent value (numerator).
        old_value: The prior value (denominator).

    Returns:
        Growth rate expressed as a percentage (e.g. 0.6 for 0.6%).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute growth")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a numeric percentage value with a fixed number of decimal places and
    a trailing percent sign.

    Example:  format_percentage(0.556, 1) -> '0.6%'
    """
    format_spec = f"{{:.{decimals}f}}%"
    return format_spec.format(value)
