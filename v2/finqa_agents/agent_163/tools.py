import os
import sqlite3
from typing import Union

# -----------------------------------------------------------------------------
# tools.py (Step 3)
# -----------------------------------------------------------------------------
# These are the ONLY interfaces the agent will be able to call at inference
# time in the *non-augmented* environment.  They purposely hide the underlying
# database schema so the agent must reason in multiple steps.
# -----------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_size_sqft(facility_type: str) -> int:
    """Internal helper – returns the approximate size in square feet for a facility.
    This function opens the SQLite database, queries the `facility_sizes` table
    and returns the integer value.  It is *not* exposed to the agent directly.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    result = cur.execute(
        "SELECT approximate_size_sqft FROM facility_sizes WHERE facility_type = ?;",
        (facility_type.lower(),),
    ).fetchone()
    conn.close()

    if result is None:
        raise ValueError(f"Unknown facility type: {facility_type}")
    return int(result[0])


# -------------------------------------------------------------------------
#                   Public tools exposed to the agent
# -------------------------------------------------------------------------

def get_switching_centers_space() -> int:
    """Return the space occupied by all switching centers (in square feet)."""
    return _fetch_size_sqft("switching centers")


def get_warehouses_space() -> int:
    """Return the space occupied by all warehouses (in square feet)."""
    return _fetch_size_sqft("warehouses")


def compute_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Compute the ratio of two numeric values.

    The ratio is returned as a float rounded to a single decimal place.  The
    agent should pass the *numerator* and *denominator* explicitly – this keeps
    the reasoning multi-hop (fetch both numbers first, then call this tool).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    ratio = float(numerator) / float(denominator)
    # one-decimal rounding to match the format of the expected answer
    return round(ratio, 1)
