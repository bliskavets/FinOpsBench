import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # every tool will open a read-only connection on demand


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Internal helper to run a SELECT that returns a single float cell."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# -----------------------------------------------------------
#                Public tools available to the agent
# -----------------------------------------------------------

def get_segment_net_sales(year: int) -> float:
    """
    Return the Enterprise Mobility Solutions segment net sales for a given year
    in millions of dollars.

    Example:
        >>> get_segment_net_sales(2008)
        8093.0
    """
    val = _fetch_one("SELECT sales_millions FROM segment_sales WHERE year = ?;", (year,))
    if val is None:
        raise ValueError(f"No segment sales data for year {year}")
    return float(val)


def get_segment_share_of_consolidated(year: int) -> float:
    """
    Return the fraction (0-1) that this segment’s net sales represented of
    Motorola’s consolidated net sales in the specified year.

    Example:
        >>> get_segment_share_of_consolidated(2009)
        0.32
    """
    val = _fetch_one(
        "SELECT share_of_consolidated FROM segment_share WHERE year = ?;", (year,)
    )
    if val is None:
        raise ValueError(f"No segment share data for year {year}")
    return float(val)


def multiply_numbers(a: float, b: float) -> float:
    """
    Utility tool that multiplies two numeric values and returns the product.
    Intended to help an agent convert segment numbers into a proxy for
    consolidated values in a separate reasoning step.
    """
    return a * b


def percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute the percentage change from old_value to new_value.  Positive values
    mean growth, negative values mean decline.  Returned value is in percent.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value is zero – percentage change undefined")
    return (new_value - old_value) / old_value * 100.0