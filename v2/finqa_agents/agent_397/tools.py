"""tools.py

High-level helper functions ("tools") that an agent can call to retrieve
information needed to answer analytical questions about the Aeronautics
segment.  The implementation hides the raw SQL and provides clean,
human-oriented abstractions.

Each function has a concise description so that an LLM-agent can
understand when to call it.
"""

import sqlite3
from typing import List

# The database file that synthetic_db_generator.py creates
_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple):
    """Executes a SELECT that is expected to return a single row / single column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned from database for params %s" % (params,))
        return row[0]

# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def list_available_years_for_operating_profit() -> List[int]:
    """
    Returns an ordered list (ascending) of all fiscal years for which the
    operating profit of the Aeronautics segment is stored in the system.
    """
    query = """
        SELECT DISTINCT year
        FROM operating_metrics
        WHERE metric = 'operating_profit'
        ORDER BY year ASC;
    """
    with sqlite3.connect(_DB_PATH) as conn:
        years = [row[0] for row in conn.execute(query)]
    return years


def get_operating_profit_for_year(year: int) -> int:
    """
    Retrieves the operating profit (in millions) of the Aeronautics
    segment for the specified fiscal year.
    Example: get_operating_profit_for_year(2010) -> 1502
    """
    query = """
        SELECT value_millions
        FROM operating_metrics
        WHERE metric = 'operating_profit' AND year = ?;
    """
    return int(_fetch_one(query, (year,)))
