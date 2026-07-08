import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a connection to the local synthetic finance sqlite database."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Tools that the agent can call
# ---------------------------------------------------------------------------

def get_properties_count_for_type(property_type: str) -> int:
    """Return the number of properties for the requested property type.

    Parameters
    ----------
    property_type : str
        The exact name stored in the database (e.g. "seniors housing operating").

    Returns
    -------
    int
        The integer value from the `number_of_properties` column.  If the type
        is not present, 0 is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT number_of_properties
            FROM property_stats
            WHERE LOWER(property_type) = LOWER(?)
            """,
            (property_type,),
        )
        row = cur.fetchone()
        return row[0] if row else 0


def get_total_properties_count() -> int:
    """Return the total number of properties across all property types.

    This looks for a row where `property_type` equals "totals" (case-insensitive).
    If no such row exists, it falls back to summing all rows in the table.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        # First try the explicit totals row
        cur.execute(
            """
            SELECT number_of_properties FROM property_stats
            WHERE LOWER(property_type) = 'totals'
            """
        )
        row = cur.fetchone()
        if row:
            return row[0]

        # Fallback – compute the sum ourselves
        cur.execute("SELECT SUM(number_of_properties) FROM property_stats")
        summed, = cur.fetchone()
        return summed if summed is not None else 0


def calculate_percentage(numerator: int, denominator: int, decimals: int = 1) -> str:
    """Return a formatted percentage string (e.g. "34.4%")."""
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when calculating percentage.")
    percentage = round(numerator / denominator * 100, decimals)
    # Using Python's rounding rules ensures we match the expected precision.
    return f"{percentage}%"