import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Helper that guarantees the database file exists before we try to open it.
# In real runs the DB will always be generated first by `synthetic_db_generator`.
# -----------------------------------------------------------------------------

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH.resolve()} – did you run the DB generator?"
        )

# -----------------------------------------------------------------------------
# TOOL 1
# -----------------------------------------------------------------------------

def get_cumulative_total_return(entity: str, report_date: str) -> Optional[float]:
    """Return the cumulative $100-investment value for the given entity on the
    specified report_date.

    Parameters
    ----------
    entity : str
        The name of the company or index (e.g., "o'reilly automotive inc .").
    report_date : str
        The date label exactly as stored in the database (e.g., "december 31 , 2011").

    Returns
    -------
    float or None
        The recorded cumulative return value, or None if no row matches.
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT value
            FROM cumulative_total_return
            WHERE entity = ? AND report_date = ?
            """,
            (entity, report_date),
        )
        row = cursor.fetchone()
    return None if row is None else float(row[0])

# -----------------------------------------------------------------------------
# TOOL 2
# -----------------------------------------------------------------------------

def compute_roi(start_value: float, end_value: float) -> float:
    """Compute Return on Investment (ROI) as a raw percentage (e.g., 32 for 32%)."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing ROI")
    return (end_value - start_value) / start_value * 100.0

# -----------------------------------------------------------------------------
# TOOL 3
# -----------------------------------------------------------------------------

def format_percentage(value: float) -> str:
    """Format a numeric percentage to the nearest whole number with a % sign."""
    return f"{round(value)}%"