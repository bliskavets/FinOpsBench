import sqlite3
from typing import List, Dict

DB_PATH = "synthetic_finance.db"  # Path where `synthetic_db_generator.py` writes the DB

#############################
# Low-level helpers (private)
#############################

def _fetch_single_value(query: str, params: tuple) -> float:
    """Internal helper that executes a query expected to return a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None or row[0] is None:
        raise ValueError("Requested data not found in commitments database.")
    return float(row[0])

#############################
# Public tools
#############################

def get_commitment_categories() -> List[str]:
    """Return a list with the names of all categories present in the commitments table.
    Example output: ["noncancelable operating leases", "other purchase commitments", "total"]."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT category FROM commitments ORDER BY id;")
    categories = [row[0] for row in cur.fetchall()]
    conn.close()
    return categories


def get_total_commitment_amount(category: str) -> float:
    """Return the TOTAL (all years) dollar amount (in millions) for the specified commitment category.
    Args:
        category: The commitment category exactly as stored in the DB, e.g. "other purchase commitments".
    Returns:
        The numeric total amount for that category.
    """
    return _fetch_single_value(
        "SELECT total_amount FROM commitments WHERE lower(category) = lower(?);", (category,)
    )


def calculate_percentage(part: float, whole: float, rounding: int = 0) -> str:
    """Utility tool to convert a ratio to a formatted percentage string.
    Args:
        part:   Numerator value.
        whole:  Denominator value.
        rounding: Number of decimal places to round to (default 0 => nearest integer).
    Returns:
        A string such as "46%" or "46.4%" depending on `rounding`.
    """
    if whole == 0:
        raise ValueError("Cannot calculate percentage with denominator equal to zero.")
    percent = (part / whole) * 100
    if rounding == 0:
        percent = round(percent)
        return f"{percent}%"
    else:
        percent = round(percent, rounding)
        return f"{percent:.{rounding}f}%"