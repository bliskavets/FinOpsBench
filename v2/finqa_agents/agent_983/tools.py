import os
import sqlite3
import statistics
from typing import List

# Path to the sqlite database.  The test harness will generate the DB in the
# current working directory under this default name.  The environment variable
# allows overriding the location during testing if needed.
DB_PATH = os.environ.get("FINANCE_DB_PATH", "synthetic_finance.db")

def _get_connection():
    """Internal helper to open a read-only connection to the finance DB."""
    # `uri=True` lets us open the database in read-only mode which is safer when
    # the same DB is re-used by many tools.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def list_years_in_range(start_year: int, end_year: int) -> List[int]:
    """Return a sorted list of all distinct financial years available in the
    database between *start_year* and *end_year* (inclusive)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year
            FROM aeronautics_operating_metrics
            WHERE year BETWEEN ? AND ?
            ORDER BY year
            """,
            (start_year, end_year),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_operating_margin(year: int) -> float:
    """Return the operating margin (in percentage terms, e.g. 10.8) for the
    specified *year*.
    If the year is not present in the database, an exception is raised."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT operating_margin FROM aeronautics_operating_metrics WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No operating margin found for year {year}.")
    return row[0]

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of *values* rounded to one decimal place.
    The return type is a float with one digit after the decimal (e.g. 11.1)."""
    if not values:
        raise ValueError("No values supplied for averaging.")
    return round(statistics.mean(values), 1)

# ---------------------------------------------------------------------------
# A mapping that could be used by smolagents for auto-registration (optional)
TOOLS = {
    "list_years_in_range": list_years_in_range,
    "get_operating_margin": get_operating_margin,
    "calculate_average": calculate_average,
}
