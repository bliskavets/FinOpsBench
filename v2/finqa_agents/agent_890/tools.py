import sqlite3
from typing import Optional

# -----------------------------------------------------------------------------
# tools.py  –  A minimal set of abstractions on top of the synthetic database
# -----------------------------------------------------------------------------
# These helpers give read-only access to the very specific facts that are needed
# to solve the task.  Each helper connects to the SQLite DB, runs the relevant
# query, returns a Python value and then immediately closes the connection so
# that the calling code never touches SQL directly.
# -----------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location created by the generator


# --- internal utility ---------------------------------------------------------

def _fetch_single_value(query: str, params: Optional[tuple] = None):
    """Execute *query* expecting exactly one row/one column and return it."""
    params = params or tuple()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned from database for query: " + query)
        return row[0]


# --- public tool functions ----------------------------------------------------

def get_total_fair_value_of_all_common_units_millions() -> float:
    """Return the aggregate fair value (expressed in million USD) attributed to
    all outstanding HEP common units at the measurement date."""
    query = "SELECT value FROM key_figures WHERE figure_name = 'fair_value_million';"
    return float(_fetch_single_value(query))


def get_total_number_of_common_units() -> int:
    """Return the total count of HEP common units that were outstanding at the
    measurement date (an integer quantity, *not* in millions)."""
    query = "SELECT value FROM key_figures WHERE figure_name = 'units_count';"
    return int(_fetch_single_value(query))


def get_book_value_of_properties_and_equipment_millions() -> float:
    """Return the book value (in million USD) assigned to the properties &
    equipment associated with the discontinued operation discussed."""
    query = "SELECT value FROM key_figures WHERE figure_name = 'props_equipment_million';"
    return float(_fetch_single_value(query))


# We export an __all__ so that `from tools import *` only brings in the helpers.
__all__ = [
    "get_total_fair_value_of_all_common_units_millions",
    "get_total_number_of_common_units",
    "get_book_value_of_properties_and_equipment_millions",
]