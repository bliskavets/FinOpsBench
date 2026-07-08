import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # Default path for the synthetic database


def _connect(db_path: str = DB_PATH):
    """Internal helper to get a connection to the SQLite DB."""
    return sqlite3.connect(db_path)


# ---------------------------- MAIN TOOLS ---------------------------------

def get_net_revenue(year: str, db_path: str = DB_PATH) -> float:
    """Return the company net revenue for the specified year (in millions).

    Args:
        year: Four-digit string representing the fiscal year (e.g. "2009").
        db_path: Optional custom path to the SQLite file.

    Returns:
        Net revenue for the given year as a float.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
            FROM financial_metrics
            WHERE year = ? AND metric = 'net_revenue';
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No net revenue data found for year {year}.")
        return float(row[0])


def get_net_wholesale_revenue_variance(db_path: str = DB_PATH) -> float:
    """Return the year-over-year variance for net wholesale revenue (in millions)."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT variance
            FROM revenue_variances
            WHERE metric = 'net_wholesale_revenue';
            """
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError("Net wholesale revenue variance not found in DB.")
        return float(row[0])


def compute_net_revenue_growth(start_year: str, end_year: str, db_path: str = DB_PATH) -> float:
    """Compute the absolute growth in net revenue between two years.

    This simply subtracts the net revenue of *start_year* from that of *end_year*.
    The result is in the same units as stored in the DB (millions).
    """
    start_val = get_net_revenue(start_year, db_path)
    end_val = get_net_revenue(end_year, db_path)
    return end_val - start_val


def calculate_percentage_contribution(part: float, whole: float, precision: int = 1) -> str:
    """Return *part* as a percentage of *whole* formatted as a string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        precision: Number of decimal places in the formatted string.

    Example:
        >>> calculate_percentage_contribution(27.7, 55.1)
        '50.3%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage contribution with a zero denominator.")
    percent = (part / whole) * 100
    return f"{percent:.{precision}f}%"