import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: Tuple) -> List[Tuple]:
    """Internal helper to run read-only queries against the local SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_discount_rate(year: int, plan_type: str = "pension") -> float:
    """
    Return the weighted-average discount rate (in percent) for the requested
    year and plan type.

    Args:
        year (int): Calendar year (e.g., 2010, 2011).
        plan_type (str): The retirement plan category (e.g., "pension",
                         "other_postretirement"). Default is "pension".

    Returns:
        float: Discount rate as a numeric percentage. Raises ValueError if the
               entry does not exist.
    """
    rows = _query_db(
        """
        SELECT rate_percent FROM discount_rates
        WHERE year = ? AND plan_type = ?
        """,
        (year, plan_type),
    )
    if not rows:
        raise ValueError(f"No discount rate found for {plan_type} in {year}.")
    # Primary-key uniqueness guarantees a single row.
    return rows[0][0]


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute percentage change from old_value to new_value using the standard
    formula ((new − old) / old) × 100.
    """
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Return a human-readable percentage string rounded to the specified precision."""
    rounded = round(value, decimals)
    return f"{rounded:.{decimals}f}%"