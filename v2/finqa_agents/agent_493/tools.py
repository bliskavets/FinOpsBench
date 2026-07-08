import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple, db_path: str) -> float:
    """Run a SQL query expected to return exactly one row with one numeric column."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Expected exactly one numeric result, got none.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Tools (to be exposed to the agent)
# ---------------------------------------------------------------------------

def get_cash_equivalents(year: int, *, db_path: Optional[str] = None) -> float:
    """
    Return the amount (in millions of USD) of cash, cash equivalents and
    marketable securities the company held at year-end for the given year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2016).
    db_path : str, optional (default "synthetic_finance.db")
        Path to the SQLite database that stores the finance data.
    """
    path = db_path or _DB_PATH
    sql = "SELECT cash_equivalents_mn FROM cash_liquidity WHERE year = ?"
    return _query_single_value(sql, (year,), path)


def get_interest_income(year: int, *, db_path: Optional[str] = None) -> float:
    """
    Return the interest income (in millions of USD) earned during the given
    fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g., 2015).
    db_path : str, optional (default "synthetic_finance.db")
        Path to the SQLite database that stores the finance data.
    """
    path = db_path or _DB_PATH
    sql = "SELECT interest_income_mn FROM interest_income WHERE year = ?"
    return _query_single_value(sql, (year,), path)


def compute_percentage(numerator: float, denominator: float) -> float:
    """
    Utility tool that returns what percentage the numerator represents of the
    denominator, rounded to one decimal place.

    Example
    -------
    >>> compute_percentage(22.8, 1100.6)
    2.1
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero")
    return round((numerator / denominator) * 100.0, 1)
