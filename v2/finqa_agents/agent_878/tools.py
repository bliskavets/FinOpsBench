import os
import sqlite3
from typing import List

# -----------------------------------------------------------------------------
# Helper to locate the SQLite DB that was created by ``synthetic_db_generator``
# -----------------------------------------------------------------------------
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(THIS_DIR, "synthetic_finance.db")


# -----------------------------------------------------------------------------
# Low-level DB access (kept private – NOT exposed as a tool)
# -----------------------------------------------------------------------------

def _get_connection(db_path: str = DEFAULT_DB_PATH):
    """Return a *read-only* connection to the SQLite database."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"The SQLite database was not found at {db_path}. Did you run the "
            "database generator first?"
        )
    # URI with immutable=1 opens the DB in read-only mode
    uri = f"file:{db_path}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Tools that the agent can call
# -----------------------------------------------------------------------------

def get_recent_advertising_years(limit: int = 3) -> List[int]:
    """Return the *most recent* ``limit`` years for which advertising-cost data exist.

    Parameters
    ----------
    limit : int, optional (default=3)
        How many years to return.  Years are returned in **descending** order
        (newest first).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT year FROM advertising_costs ORDER BY year DESC LIMIT ?""", (limit,)
        )
        rows = cur.fetchall()
    # ``rows`` is a list of tuples like [(2015,), (2014,), ...]
    return [row[0] for row in rows]


def get_advertising_cost(year: int) -> int:
    """Return the advertising cost (in millions of USD) for a given ``year``."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT cost_millions FROM advertising_costs WHERE year = ?", (year,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No advertising-cost data available for year {year}.")
    return row[0]


def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of the supplied ``values`` list."""
    if not values:
        raise ValueError("Cannot compute an average of an empty list.")
    return sum(values) / len(values)


def round_to_nearest_25(value: float) -> int:
    """Round ``value`` to the nearest multiple of 25 (millions)."""
    lower = 25 * (value // 25)
    upper = lower + 25
    # Normal 0.5-up rounding rule
    if abs(value - lower) <= abs(value - upper):
        return int(lower)
    else:
        return int(upper)
