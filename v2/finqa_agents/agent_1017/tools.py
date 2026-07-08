import sqlite3
from typing import List, Optional

# Path to the synthetic finance database generated in the previous step.
DB_PATH = "synthetic_finance.db"

##############################
# High-level helper routines #
##############################

def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # Note: URI mode with query parameter immutable=1 opens the DB read-only.
    # This prevents the agent from mutating the data accidentally.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

################################
#            TOOLS             #
################################


def list_acquisitions() -> List[str]:
    """
    Return a list with the names of all acquisitions stored in the database.
    Useful when the agent needs to discover the exact acquisition name that
    should be queried in the subsequent steps.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM acquisitions ORDER BY name;")
        return [row[0] for row in cur.fetchall()]


def get_available_valuation_items(acquisition_name: str) -> List[str]:
    """
    Given an acquisition name, return the list of item names for which an
    estimated fair value was recorded. This helps the agent to learn how a
    particular item is spelled inside the database before requesting its
    value explicitly.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT av.item_name
            FROM acquisitions AS a
            JOIN acquisition_values AS av ON av.acquisition_id = a.id
            WHERE a.name = ?
            ORDER BY av.item_name;
            """,
            (acquisition_name,),
        )
        return [row[0] for row in cur.fetchall()]


def get_item_fair_value(acquisition_name: str, item_name: str) -> Optional[float]:
    """
    Return the numeric fair-value (in millions of USD) recorded for the given
    item within the specified acquisition. If the pair isn't found, `None` is
    returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT av.fair_value
            FROM acquisitions AS a
            JOIN acquisition_values AS av ON av.acquisition_id = a.id
            WHERE a.name = ? AND LOWER(av.item_name) = LOWER(?)
            LIMIT 1;
            """,
            (acquisition_name, item_name),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Calculate `numerator / denominator * 100` and format the result as a
    percentage string (e.g., "17.4%") rounded to the desired number of
    decimal places (default = 1).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is 0.")
    pct = round((numerator / denominator) * 100, decimals)
    return f"{pct}%"