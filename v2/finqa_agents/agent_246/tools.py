import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default path created by synthetic_db_generator.py


def _query_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to fetch single integer value from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row and row[0] is not None:
        return int(row[0])
    return None


def get_segment_net_sales(fiscal_year: int, segment_name: str) -> int:
    """
   Return net sales (integer, in millions) for a given reporting segment and fiscal year.
    Example use-case: Determine how many millions of dollars in net sales the
    'food and ingredients' segment generated in 2006.
    """
    result = _query_single_value(
        """
        SELECT net_sales
        FROM segment_sales
        WHERE fiscal_year = ? AND LOWER(segment) = LOWER(?)
        """,
        (fiscal_year, segment_name),
    )
    if result is None:
        raise ValueError("No data found for the requested segment/year combination.")
    return result


def get_total_company_net_sales(fiscal_year: int) -> int:
    """
   Return total company net sales (integer, in millions) for a given fiscal year.
    Internally this fetches the row where segment name is 'total'.
    """
    result = _query_single_value(
        """
        SELECT net_sales
        FROM segment_sales
        WHERE fiscal_year = ? AND LOWER(segment) = 'total'
        """,
        (fiscal_year,),
    )
    if result is None:
        raise ValueError("Total net sales for the given year not found.")
    return result


def calculate_percentage(part: int, whole: int) -> str:
    """
   Calculate what percentage the `part` is of `whole`, rounded to the nearest whole number.
    Returns the result as a string with a trailing '%', e.g., '28%'.
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when computing percentage.")
    percentage = round((part / whole) * 100)
    return f"{percentage}%"