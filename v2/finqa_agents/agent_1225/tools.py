import sqlite3
from pathlib import Path
from typing import List, Tuple

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _fetch_single(query: str, params: Tuple) -> float:
    """Execute a query that is expected to return a single real value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for parameters: %s" % (params,))
    return row[0]

# ---------------------------------------------------------------------------
# Public tools available for the agent
# ---------------------------------------------------------------------------

def get_available_years(entity: str) -> List[int]:
    """Return the list of years for which cumulative performance data exists for a given entity (case-insensitive)."""
    entity_norm = entity.lower()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT year FROM performance WHERE entity = ? ORDER BY year ASC", (entity_norm,)
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years

def get_cumulative_return(entity: str, year: int) -> float:
    """Return the cumulative $ value (starting from $100 at 12/31/05) for the specified entity and year.

    Example:
        get_cumulative_return("cme group inc.", 2007) -> 188.81
    """
    entity_norm = entity.lower()
    return _fetch_single(
        "SELECT value FROM performance WHERE entity = ? AND year = ?", (entity_norm, year)
    )

def compute_ratio(numerator: float, denominator: float) -> float:
    """Return the raw ratio (numerator / denominator)."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing ratio.")
    return numerator / denominator

def round_to_two_decimals(value: float) -> float:
    """Round the given value to two decimal places in the conventional financial format."""
    return round(value, 2)
