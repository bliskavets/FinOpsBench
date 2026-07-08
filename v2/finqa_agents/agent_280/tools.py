import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path("synthetic_finance.db")  # Default location created by synthetic_db_generator.py


def _query_single_value(sql: str, params: tuple) -> int:
    """Internal helper to run a SELECT statement that must return exactly one row
    with a single numeric column. Returns the value as an int.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{_DB_PATH.resolve()}'. "
            "Run synthetic_db_generator.py first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results for params=" + str(params))
        return int(row[0])


def get_additions_amount(year: int) -> int:
    """
    Retrieve the *additions* amount (in thousands USD) for the specified fiscal
    `year` from the accumulated_depreciation schedule.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2009) for which to obtain the additions figure.

    Returns
    -------
    int
        Absolute value of additions in thousands USD for the given year.
    """
    sql = """
        SELECT amount
        FROM   accumulated_depreciation
        WHERE  year = ? AND category = 'additions'
    """
    return _query_single_value(sql, (year,))


def get_deductions_amount(year: int) -> int:
    """
    Retrieve the *deductions* amount (in thousands USD) for the specified fiscal
    `year` from the accumulated_depreciation schedule.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2009) for which to obtain the deductions figure.

    Returns
    -------
    int
        Absolute value of deductions in thousands USD for the given year.
    """
    sql = """
        SELECT amount
        FROM   accumulated_depreciation
        WHERE  year = ? AND category = 'deductions'
    """
    return _query_single_value(sql, (year,))
