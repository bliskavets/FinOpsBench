import sqlite3
from typing import Union

DB_PATH = 'synthetic_finance.db'

# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_metric_amount(year: int, metric: str) -> Union[int, None]:
    """
    Retrieve the amount (in millions) for a given metric and fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2013).
    metric : str
        The exact metric name as stored in the database (case-insensitive match).

    Returns
    -------
    int | None
        The amount in millions for the requested metric & year, or None if not found.

    Usage example (for the agent):
        amount_2013 = get_metric_amount(2013, 'net cash provided by operating activities')
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute(
        """
        SELECT amount FROM cash_flow
        WHERE year = ? AND lower(metric) = lower(?)
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def calculate_percentage_change(new_value: int, old_value: int) -> float:
    """
    Calculate the percentage change between two numeric values.

    Percentage change is defined as (new - old) / old * 100.

    Parameters
    ----------
    new_value : int
        The value for the more recent period.
    old_value : int
        The value for the prior period.

    Returns
    -------
    float
        The percentage change expressed as a float (e.g., 10.5 means 10.5%).

    Example:
        >>> calculate_percentage_change(110, 100)
        10.0
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    return (new_value - old_value) / old_value * 100.0
