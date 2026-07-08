import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def fetch_net_revenue(year: int) -> Union[float, None]:
    """
    Retrieve the net revenue (in millions of USD) for a given fiscal year
    from the finance database.

    Args:
        year (int): Fiscal year to look up (e.g., 2002, 2003).

    Returns:
        float | None: The net revenue value if the year exists, otherwise None.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT amount FROM net_revenue WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def compute_percentage_change(old_value: float, new_value: float, precision: int = 1) -> str:
    """
    Compute the percent change between two numeric values and return it
    formatted as a percentage string.

    Args:
        old_value (float): The baseline value (denominator).
        new_value (float): The comparison value (numerator).
        precision (int, optional): Number of decimal places to round to. Defaults to 1.

    Returns:
        str: Formatted percent change, e.g., "0.1%".
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change.")

    pct = (new_value - old_value) / old_value * 100
    fmt = f"{{:.{precision}f}}%"
    return fmt.format(pct)
