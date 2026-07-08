import os
import sqlite3
from typing import List, Optional

# Default path to the SQLite database.  The environment variable allows tests to
# redirect the code to a different database location if needed.
DB_PATH: str = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Internal helper to obtain a read-only SQLite connection to the database."""
    path = db_path or DB_PATH
    # Using URI mode with immutable flag guarantees we do not accidentally modify the DB.
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core data-access tools (needed to answer the question)
# ---------------------------------------------------------------------------

def list_dva_sensitivity_years() -> List[int]:
    """Return a sorted list of years for which DVA sensitivity data is available."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM dva_sensitivity ORDER BY year ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_dva_sensitivity_value(year: int) -> float:
    """Return the DVA sensitivity (in millions) for a given calendar year.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2011, 2012).

    Returns
    -------
    float
        Sensitivity to a one-basis-point increase in JPMorgan Chase`s credit spread.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT sensitivity_millions FROM dva_sensitivity WHERE year = ?;", (year,)
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"No DVA sensitivity data found for year {year}.")
    return float(result[0])


# ---------------------------------------------------------------------------
# Pure-computation helper tools
# ---------------------------------------------------------------------------

def compute_percentage_change(old_value: float, new_value: float, precision: int = 2) -> str:
    """Compute percentage change from `old_value` to `new_value`.

    This helper performs numerical computation only and does not touch the database.

    Parameters
    ----------
    old_value : float
        Baseline value (denominator of the percentage change formula).
    new_value : float
        Updated value (numerator part).
    precision : int, optional
        Number of decimal places in the formatted percentage string. Default is 2.

    Returns
    -------
    str
        Formatted percentage change string, e.g. "-2.86%".
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change.")
    change_pct = ((new_value - old_value) / old_value) * 100
    return f"{change_pct:.{precision}f}%"


# ---------------------------------------------------------------------------
# Additional (not strictly necessary) helper – may distract a careless agent
# ---------------------------------------------------------------------------

def get_average_dva_sensitivity() -> float:
    """Return the average DVA sensitivity (in millions) across all years in the DB.

    This function is NOT required to answer the specific question but could tempt
    an agent into irrelevant calculations, increasing the complexity of the
    reasoning space.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT AVG(sensitivity_millions) FROM dva_sensitivity;")
        (avg_val,) = cur.fetchone()
    return float(avg_val)