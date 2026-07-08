import sqlite3
from typing import List

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple):
    """Helper that executes a query expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters: %s" % (params,))
        return row[0]
    finally:
        conn.close()


def list_years_for_category(category: str) -> List[int]:
    """
    Return a list of all years that have a row for the specified category
    (e.g., "deductions") in the accumulated_depreciation table.
    The years are returned in ascending order.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM accumulated_depreciation
            WHERE category = ?
            ORDER BY year ASC;
            """,
            (category,),
        )
        rows = cur.fetchall()
        return [r[0] for r in rows]
    finally:
        conn.close()


def get_deductions_amount(year: int) -> int:
    """
    Return the absolute value (in thousands of dollars) of the deductions amount
    for the specified year. If the year is not found, it raises a ValueError.
    """
    return _query_single_value(
        "SELECT amount_thousands FROM accumulated_depreciation WHERE year = ? AND category = 'deductions';",
        (year,),
    )


def compute_difference(later_amount: int, earlier_amount: int) -> int:
    """
    Compute the increase (positive difference) between two amounts.
    The caller should supply the later year's amount first and the earlier year's amount second.
    """
    return later_amount - earlier_amount
