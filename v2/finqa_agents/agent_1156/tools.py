import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # all tools use the same DB file

############################
#        DB HELPERS        #
############################

def _run_query(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper – executes *read-only* query and returns all rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

############################
#          TOOLS           #
############################

def list_all_acquisitions() -> List[str]:
    """Return a list with the unique names of acquisitions stored in the system."""
    rows = _run_query("""
        SELECT DISTINCT acquisition_name FROM purchase_price_allocation
    """)
    return [r[0] for r in rows]


def get_amount_for_category(acquisition_name: str, category: str) -> int:
    """Given an acquisition name and a category (e.g. 'goodwill'), return the amount in thousands of USD.
    The function raises a ValueError if the pair is not found.
    """
    rows = _run_query(
        """
        SELECT amount FROM purchase_price_allocation
        WHERE acquisition_name = ? AND LOWER(category) = LOWER(?)
        """,
        (acquisition_name, category),
    )
    if not rows:
        raise ValueError(f"No entry for {category!r} in acquisition {acquisition_name!r}")
    return rows[0][0]


def calculate_percentage(numerator: int, denominator: int, rounding: str = "nearest_int") -> str:
    """Return the percentage of numerator over denominator formatted as a string, e.g. '36%'.
    By default, the result is rounded to the nearest whole number.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a percentage.")
    percent = (numerator / denominator) * 100
    if rounding == "nearest_int":
        percent = round(percent)
    return f"{int(percent)}%"