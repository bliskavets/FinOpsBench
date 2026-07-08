import sqlite3
from pathlib import Path
from typing import Optional

# Default path where the synthetic database generator stores the DB.
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Create a read-only connection to the SQLite database."""
    # The uri trick with mode=ro prevents accidental writes from within tools.
    uri = f"file:{db_path.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _fetch_single_value(query: str, params: tuple, column: str) -> Optional[float]:
    """Utility to run a query that should return exactly one row/column."""
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[column]

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_units_thousands(row_label: str, as_of_date: str) -> Optional[float]:
    """
   Return the number of RSU units (in thousands) for a given row label and date.
    Example: get_units_thousands("nonvested", "2009-12-31") ➜ 1415.0
    """
    query = (
        "SELECT units_thousands FROM performance_rsu_status "
        "WHERE row_label = ? AND as_of_date = ?"
    )
    return _fetch_single_value(query, (row_label, as_of_date), "units_thousands")


def get_fair_value_per_unit(row_label: str, as_of_date: str) -> Optional[float]:
    """
   Return the weighted-average fair value per RSU unit for the specified label/date.
    Example: get_fair_value_per_unit("nonvested", "2009-12-31") ➜ 25.24
    """
    query = (
        "SELECT fair_value FROM performance_rsu_status "
        "WHERE row_label = ? AND as_of_date = ?"
    )
    return _fetch_single_value(query, (row_label, as_of_date), "fair_value")


def calculate_total_rsu_value(units_thousands: float, fair_value: float) -> float:
    """
   Compute the total dollar value (in thousands) represented by the given number
    of RSUs and the per-unit fair value.

    total_value = units_thousands × fair_value
    """
    return units_thousands * fair_value


# A list of the callable tool objects expected by smol-agents style frameworks.
__all__ = [
    "get_units_thousands",
    "get_fair_value_per_unit",
    "calculate_total_rsu_value",
]