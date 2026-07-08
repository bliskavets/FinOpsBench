import sqlite3
from pathlib import Path
from typing import List, Optional

_DB_PATH = Path("synthetic_finance.db")

######################################################################
# Internal helpers (not intended to be called by the language agent) #
######################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a connection to the local SQLite database that contains the
    synthetic financial data. The location is fixed to `synthetic_finance.db`.
    The helper is *not* exposed as a tool – only used inside the public tools
    below.
    """
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic database does not exist. Make sure to run "
            "synthetic_db_generator.py before using the tools."
        )
    return sqlite3.connect(_DB_PATH)

###################################################
# Public tools – these are visible to the agent.  #
###################################################

def get_available_years() -> List[int]:
    """Return a list with all fiscal years for which warranty–reserve data
    exist in the database. An agent can call this first to discover which
    years can subsequently be queried.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM warranty_reserve_yearly ORDER BY year")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_end_of_year_warranty_reserve(year: int) -> Optional[float]:
    """Return the warranty-reserve balance at 31 December of the requested
    year. If no record exists for that year, the function returns ``None``.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT balance_end FROM warranty_reserve_yearly WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def calculate_absolute_change(old_value: float, new_value: float) -> float:
    """Compute the arithmetic difference ``new_value − old_value``.
    This is provided as a stand-alone tool so that multi-step reasoning is
    required (difference first, then percentage, etc.).
    """
    return new_value - old_value


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value* expressed
    as a plain number (e.g. 42.0 for 42 %)."""
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")
    return (new_value - old_value) / old_value * 100.0