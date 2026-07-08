import sqlite3
from typing import Optional

# Path to the SQLite database created by ``synthetic_db_generator.py``
DB_PATH = "synthetic_finance.db"


def _query_spread(region_keyword: str, year: int) -> Optional[float]:
    """Internal helper that returns the annual crack spread for a region in a given year.
    The function performs an exact‐match search on the *region* column.
    Returns ``None`` if the entry is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT spread
        FROM annual_crack_spreads
        WHERE region = ? AND year = ?
        LIMIT 1;
        """,
        (region_keyword, year),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


# ---------------------------
# Tools exposed to the agent
# ---------------------------

def get_chicago_2008_spread() -> float:
    """Return the 2008 average crack spread (dollars per barrel) for the Chicago LLS 6-3-2-1 market."""
    spread = _query_spread("chicago lls 6-3-2-1", 2008)
    if spread is None:
        raise ValueError("Chicago 2008 spread not found in the database.")
    return spread


def get_gulf_coast_2008_spread() -> float:
    """Return the 2008 average crack spread (dollars per barrel) for the U.S. Gulf Coast LLS 6-3-2-1 market."""
    spread = _query_spread("us gulf coast lls 6-3-2-1", 2008)
    if spread is None:
        raise ValueError("Gulf Coast 2008 spread not found in the database.")
    return spread


def compute_difference(value_a: float, value_b: float) -> float:
    """Compute the arithmetic difference ``value_a − value_b``.
    Useful for comparing two monetary values obtained from other tools.
    """
    return value_a - value_b
