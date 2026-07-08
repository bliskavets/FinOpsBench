import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Utility helper to execute a SELECT that returns exactly one numeric column and one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query")
        return row[0]
    finally:
        conn.close()


def get_beginning_deferred_sales_balance(year: int) -> Union[int, float]:
    """
    Return the beginning-of-year balance of Deferred Sales Inducements (DSI) for the given year.

    Args:
        year (int): Reporting year (e.g., 2010).

    Returns:
        float | int: beginning balance for the year.
    """
    query = """
        SELECT balance_begin
        FROM deferred_sales_inducements
        WHERE year = ?
    """
    return _fetch_single_value(query, (year,))


def get_ending_deferred_sales_balance(year: int) -> Union[int, float]:
    """
    Return the end-of-year balance of Deferred Sales Inducements (DSI) for the given year.

    Args:
        year (int): Reporting year.

    Returns:
        float | int: ending balance for the year.
    """
    query = """
        SELECT balance_end
        FROM deferred_sales_inducements
        WHERE year = ?
    """
    return _fetch_single_value(query, (year,))