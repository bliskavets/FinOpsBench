import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

############################
# Helper (internal)        #
############################

def _fetch_one(query: str, params: tuple):
    """Utility to fetch a single value from the SQLite DB."""
    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    return row[0] if row else None

############################
# Public tools             #
############################

def list_acquisition_names() -> List[str]:
    """
    Return a list with the names of all acquisitions stored in the system.
    Useful as a starting point when you are not sure which acquisition you want
    to inspect.
    """
    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        cur.execute("SELECT name FROM acquisitions")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_acquisition_id(acquisition_name: str) -> int:
    """
    Given the exact acquisition name, return its internal identifier.
    The identifier can later be used with other tools that require an
    acquisition_id parameter.
    """
    return _fetch_one(
        "SELECT id FROM acquisitions WHERE name = ?", (acquisition_name,)
    )


def get_line_item_amount(acquisition_id: int, line_item_name: str) -> float:
    """
    Retrieve the monetary amount (in millions of dollars) for a specific line
    item of an acquisition, e.g. "acquired technology" or "total
    consideration".
    """
    return _fetch_one(
        """
        SELECT amount_millions
        FROM acquisition_line_items
        WHERE acquisition_id = ? AND lower(line_item) = lower(?)
        """,
        (acquisition_id, line_item_name),
    )


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Compute `numerator / denominator * 100` and return it as a string rounded
    to the desired number of decimal places, followed by a percent sign.
    Example: calculate_percentage(3.8, 26.0) -> "14.6%" (with decimals=1).
    """
    if denominator == 0:
        raise ValueError("Denominator must be non-zero to compute a percentage.")
    pct = round(numerator / denominator * 100, decimals)
    # Ensure consistent formatting with the requested number of decimals
    pct_str = f"{pct:.{decimals}f}%" if decimals > 0 else f"{int(pct)}%"
    return pct_str
