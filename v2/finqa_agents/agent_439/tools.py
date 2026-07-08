"""
Tools for querying the synthetic finance database.
Each tool is a thin, human-readable abstraction over the underlying SQLite
schema created by `synthetic_db_generator.py`.

Only the functions required to eventually compute the answer are exposed.
No direct SQL access is granted to the agent – it must rely on these helper
functions.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helper – we keep it private (not to be used as a tool directly)
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _connect():
    """Return a connection to the local SQLite database (read-only)."""
    # `check_same_thread=False` so that multiple calls from threaded agents
    # will still work.
    return sqlite3.connect(_DB_PATH.as_posix(), check_same_thread=False)


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_rating_categories(year: int) -> List[str]:
    """
    Return all rating categories that have an exposure entry for the given year.
    This helps the agent to discover what categories exist before drilling in
    for a single value.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT rating_category
        FROM derivative_receivables
        WHERE year = ?
        ORDER BY rating_category ASC
        """,
        (year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_exposure_net_all_collateral(rating_category: str, year: int) -> Optional[float]:
    """
    Retrieve the exposure (net of all collateral, in millions of USD) for the
    provided `rating_category` and `year`.

    If no matching row exists, None is returned.
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT exposure_net_all_collateral
        FROM derivative_receivables
        WHERE rating_category = ? AND year = ?
        LIMIT 1
        """,
        (rating_category, year),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# The following helper is optional but provides an arithmetic utility so that
# an agent may off-load the computation if it prefers.

def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> float:
    """
    Compute `numerator / denominator` rounded to the desired `precision`.
    This is intentionally separated from data-fetching so that the agent must
    perform at least two hops (data retrieval + arithmetic) to reach the final
    answer.
    """
    if denominator == 0:
        raise ValueError("Denominator is zero – cannot divide by zero.")
    return round(numerator / denominator, precision)