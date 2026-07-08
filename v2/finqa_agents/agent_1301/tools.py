import sqlite3
from pathlib import Path
from typing import Optional

# Default location of the synthetic DB.  The tests will always create the DB
# in the working directory with this name (see synthetic_db_generator.py).
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal only (not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(entity: str, year: int) -> Optional[float]:
    """Internal helper that queries the DB and returns the value (or None)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at {DB_PATH}, but the file was not found."
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM shareholder_returns
            WHERE LOWER(entity_name) = LOWER(?) AND year = ?
            """,
            (entity, year),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Public tools that an agent can invoke
# ---------------------------------------------------------------------------

def get_shareholder_return(entity_name: str, year: int) -> float:
    """
    Retrieve the cumulative shareholder return for a particular entity in a given year.

    Parameters
    ----------
    entity_name : str
        The exact name of the entity as it appears in the disclosure (e.g.,
        "state street corporation").  Case-insensitive.
    year : int
        Calendar year of interest.

    Returns
    -------
    float
        The cumulative return figure (assumes $100 invested at the base date).
    """
    value = _fetch_single_value(entity_name, year)
    if value is None:
        raise ValueError(
            f"No data available for entity '{entity_name}' in year {year}."
        )
    return value


def compute_roi_percentage(initial_value: float, final_value: float) -> float:
    """
    Compute the return-on-investment (ROI) percentage between two monetary values.

    ROI = (final – initial) / initial * 100

    Parameters
    ----------
    initial_value : float
        Starting amount.
    final_value : float
        Ending amount.

    Returns
    -------
    float
        ROI expressed as a percentage (e.g., -45.0 for a 45% loss).
    """
    if initial_value == 0:
        raise ZeroDivisionError("Initial value cannot be zero when computing ROI.")
    return (final_value - initial_value) / initial_value * 100.0
