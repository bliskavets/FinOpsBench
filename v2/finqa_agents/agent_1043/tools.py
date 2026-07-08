import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# tools.py – Abstractions over the synthetic SQLite database that allow an
#            agent (or a simple script in correct_plan.py) to retrieve the
#            necessary information to compute the percentage change in
#            Cadence’s goodwill balance between two fiscal years.
# -----------------------------------------------------------------------------
# NOTE: Tools never expose raw SQL access.  They wrap the minimal queries we
#       want the agent to be able to perform.
# -----------------------------------------------------------------------------

# Default location of the database can be overridden by setting the environment
# variable ``SYNTHETIC_DB_PATH``.
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Helper – internal DB connection context manager (not exposed as a tool).
###############################################################################

def _get_connection():
    """Return a connection to the synthetic finance database."""
    # We use `check_same_thread=False` to allow potential threaded usage.
    return sqlite3.connect(_DB_PATH, check_same_thread=False)

###############################################################################
# TOOL 1: Retrieve goodwill balance for a specific fiscal year.
###############################################################################

def get_goodwill_balance(year: int) -> float:
    """Return Cadence's goodwill balance (in thousands USD) for the given year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2016, 2017).

    Returns
    -------
    float
        The goodwill balance for the specified fiscal year expressed in
        thousands of U.S. dollars.  Raises a ValueError if no data exists.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT balance_thousands
              FROM goodwill_balances
             WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No goodwill balance found for year {year}.")
        return float(row[0])

###############################################################################
# TOOL 2: Compute absolute change between two numeric values.
###############################################################################

def compute_absolute_change(old_value: float, new_value: float) -> float:
    """Compute the arithmetic difference new_value - old_value.

    Intended to be chained after retrieving balances with `get_goodwill_balance`.
    """
    return new_value - old_value

###############################################################################
# TOOL 3: Convert an absolute change into a percentage change.
###############################################################################

def convert_change_to_percentage(original_value: float, change: float) -> float:
    """Return the percentage that *change* represents relative to *original_value*.

    The result is expressed as a percentage (e.g., 16.3 for 16.3%).
    """
    if original_value == 0:
        raise ZeroDivisionError("Original value cannot be zero when computing percentage change.")
    return (change / original_value) * 100

###############################################################################
# TOOL 4: Convenience tool – directly compute percentage change between two years.
#         Provided for completeness; the correct plan will rely on the multi-hop
#         usage of tools 1–3, but agents may discover and use this helper.
###############################################################################

def get_goodwill_percentage_change(start_year: int, end_year: int) -> float:
    """Return the percentage change in goodwill between *start_year* and *end_year*.
    This is a one-hop helper wrapping tools 1–3.
    """
    start_val = get_goodwill_balance(start_year)
    end_val = get_goodwill_balance(end_year)
    diff = compute_absolute_change(start_val, end_val)
    return convert_change_to_percentage(start_val, diff)

__all__: List[str] = [
    "get_goodwill_balance",
    "compute_absolute_change",
    "convert_change_to_percentage",
    "get_goodwill_percentage_change",
]