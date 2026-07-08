import sqlite3
from pathlib import Path
from typing import List

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# -----------------------------------------------------------------------------

def _query_value(facility_type: str, region: str, as_of_date: str) -> float:
    """Internal helper that executes the SQL and returns the square-footage
    value stored in millions of square feet for the requested parameters.
    If no row exists, returns 0.0.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT square_feet_mil
        FROM facilities
        WHERE facility_type = ?
          AND region = ?
          AND as_of_date = ?
        """,
        (facility_type, region, as_of_date),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else 0.0


# -----------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# -----------------------------------------------------------------------------

def list_facility_types(as_of_date: str) -> List[str]:
    """Return a list of the distinct facility types (e.g. owned, leased) that
    existed on the given date."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """SELECT DISTINCT facility_type FROM facilities WHERE as_of_date = ?""",
        (as_of_date,),
    )
    types = [r[0] for r in cur.fetchall()]
    conn.close()
    return types


def get_square_feet(facility_type: str, region: str, as_of_date: str) -> float:
    """Return the square footage (in millions of sq ft) for the specified
    facility_type (owned / leased), region and date. Returns 0.0 if the entry
    does not exist.
    """
    return _query_value(facility_type, region, as_of_date)


def format_percentage(numerator: float, denominator: float) -> str:
    """Helper to convert a ratio into a percentage string rounded to the nearest
    whole number, expressed like '56%'.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing percentage")
    pct = round((numerator / denominator) * 100)
    return f"{int(pct)}%"