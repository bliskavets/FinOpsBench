import sqlite3
from functools import lru_cache

DB_PATH = "synthetic_finance.db"

@lru_cache(maxsize=None)
def _get_connection():
    """Singleton-like connection creator so every tool call shares the same read-only connection."""
    # `check_same_thread=False` allows usage from different threads if agent does that.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


def get_company_total_return(company_name: str, year_label: str) -> float:
    """
    Return the indexed total return for a given company and year label.

    Parameters
    ----------
    company_name : str
        Full company name as stored in the database (case-insensitive match).
    year_label : str
        The label exactly as reported (e.g., '12/14').

    Returns
    -------
    float
        Total return value (e.g., 176.94).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT total_return
        FROM stock_performance
        WHERE LOWER(company) = LOWER(?) AND label = ?
        LIMIT 1;
        """,
        (company_name, year_label),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No total return data found for {company_name} and label {year_label}.")
    return float(row[0])


def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """
    Calculate percentage change between `start_value` and `end_value`.

    Formula: ((end - start) / start) * 100
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must not be zero for percentage change calculation.")
    return (end_value - start_value) / start_value * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """
    Format a float as a percentage string with the given number of decimal places.
    Example: 24.678 -> '24.7%'
    """
    format_str = "{:." + str(decimals) + "f}%"
    return format_str.format(value)
