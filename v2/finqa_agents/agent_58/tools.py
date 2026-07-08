import os
import sqlite3
from typing import List

# Internal helper to locate the synthetic database. The environment variable
# can be overridden during evaluation, otherwise the default name created by
# `synthetic_db_generator.py` is used.
_DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection():
    """Return a read-only SQLite connection to the synthetic finance DB."""
    # The URI trick opens the database in read-only mode which is safer for tools
    uri = f"file:{_DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
#                             DATA ACCESS TOOLS
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a list of all years for which staff data exists in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM staff_numbers ORDER BY year")
        rows = cur.fetchall()
        return [r[0] for r in rows]


def get_staff_count_for_year(year: int) -> int:
    """Return the total staff number recorded for a given year.

    Parameters
    ----------
    year : int
        The fiscal year of interest, e.g. 2013.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT staff_count FROM staff_numbers WHERE year = ?", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No staff data found for year {year}.")
        return row[0]


# ---------------------------------------------------------------------------
#                              UTILITY TOOLS
# ---------------------------------------------------------------------------

def compute_percentage_change(new_value: int, old_value: int, decimals: int = 1) -> str:
    """Compute percentage change between two numeric values.

    Returns a string already formatted with a trailing '%' sign and rounded
    to the specified number of decimal places. A change that rounds to an
    integer (e.g. 2.0) is returned without the trailing decimal part ("2%").
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")

    change = (new_value - old_value) / old_value * 100
    rounded = round(change, decimals)
    # Format nicely: 1.0 -> "1%", 1.5 -> "1.5%"
    if rounded == int(rounded):
        return f"{int(rounded)}%"
    return f"{rounded}%"