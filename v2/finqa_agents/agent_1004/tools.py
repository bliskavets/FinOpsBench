import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"


def _execute_query(query: str, params: Tuple = ()):
    """Internal helper to run a read-only query against the finance DB and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def list_available_periods() -> List[str]:
    """Return the list of reporting periods that have individual data (excludes the aggregated 'total' row)."""
    rows = _execute_query(
        "SELECT period FROM stock_repurchases WHERE period <> 'total';"
    )
    return [r[0] for r in rows]


def get_average_price_for_period(period: str) -> float:
    """Given a period name such as 'october', 'november', or 'december', return the average price paid per share for that period.
    Raises ValueError if the period does not exist.
    """
    rows = _execute_query(
        "SELECT avg_price_paid FROM stock_repurchases WHERE period = ?;", (period.lower(),)
    )
    if not rows:
        raise ValueError(f"No data for period '{period}'.")
    return rows[0][0]


def compute_range(values: List[float]) -> float:
    """Compute the mathematical range (max - min) of a list of numeric values rounded to 2 decimal places."""
    if not values:
        raise ValueError("No values provided to compute range.")
    return round(max(values) - min(values), 2)