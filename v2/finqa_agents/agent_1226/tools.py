import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default path used by generator

# ---------------------------------------------------------------------------
# Low-level helper (kept internal – not exposed in __all__)
# ---------------------------------------------------------------------------

def _fetch_metric_amount(metric: str, year: int, db_path: str = DB_PATH) -> Optional[float]:
    """Return the numeric `amount` stored in the DB for *metric* and *year*.
    If no row exists the function returns *None*.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
          FROM warranty_stats
         WHERE metric = ? AND year = ?
        """,
        (metric, year),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])

# ---------------------------------------------------------------------------
# Public tool functions (these will be available to the agent)
# ---------------------------------------------------------------------------


def get_accruals_for_warranties_issued(year: int, db_path: str = DB_PATH) -> float:
    """Return the dollar value of *accruals for warranties issued during the year*
    for the specified *year*.
    
    Example usage:
        >>> get_accruals_for_warranties_issued(2012)
        42.0
    """
    metric = "accruals_for_warranties_issued"
    amount = _fetch_metric_amount(metric, year, db_path)
    if amount is None:
        raise ValueError(f"No data available for year {year}.")
    return amount


def calculate_percent_change(new_value: float, old_value: float) -> float:
    """Compute the percent change from *old_value* to *new_value*.

    The raw numeric percentage (e.g. 50.0 for a 50 % increase) is returned.
    A separate formatting helper is provided if a human-readable string is
    required.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* (a numeric percent) as a percentage string.

    If *value* is an integer it will be formatted without decimal places; else
    it will keep *decimals* decimal positions. For instance, 50.0 → "50%",
    12.345 → "12.3%" (with the default of one decimal place).
    """
    if abs(value - round(value)) < 1e-9:
        return f"{int(round(value))}%"
    return f"{round(value, decimals)}%"


__all__ = [
    "get_accruals_for_warranties_issued",
    "calculate_percent_change",
    "format_percentage",
]