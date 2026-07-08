import sqlite3
from functools import lru_cache
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # Default relative path used by both the generator and the tools

# ---------------------------------------------------------------------------
# Connection helpers
# ---------------------------------------------------------------------------


def _get_connection():
    """Return a *new* SQLite connection to the synthetic finance database."""
    # Isolation level None gives autocommit behaviour – fine for read-only usage here.
    return sqlite3.connect(DB_PATH, isolation_level=None)


# ---------------------------------------------------------------------------
# Helper tool 1: discover existing segments
# ---------------------------------------------------------------------------

def list_available_segments() -> List[str]:
    """
    Return the list of all segment names that exist in the database.
    Example response: ["Engineered Products and Solutions", "Transportation and Construction Solutions"].
    """
    with _get_connection() as con:
        cur = con.execute("SELECT name FROM segments ORDER BY name")
        rows = cur.fetchall()
        return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# Helper tool 2: translate a human segment name to its internal id
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_segment_id(segment_name: str) -> Optional[int]:
    """
    Given a human-readable segment name, return the numeric segment_id used in
    the database, or None if the segment does not exist.
    """
    with _get_connection() as con:
        cur = con.execute(
            "SELECT id FROM segments WHERE name = ?", (segment_name,)
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Tool 3: obtain narrative growth percentages (if they exist)
# ---------------------------------------------------------------------------

def get_growth_percent(segment_name: str, start_year: int, end_year: int) -> Optional[float]:
    """
    Retrieve the growth percentage that was explicitly reported in the
    narrative for a particular segment and time window.  The value is returned
    as a float, e.g. 7.0 for "7 %".  If no such narrative value exists, the
    function returns None.
    """
    segment_id = get_segment_id(segment_name)
    if segment_id is None:
        return None

    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT growth_percent
              FROM narrative_growth
             WHERE segment_id = ? AND year_from = ? AND year_to = ?
            """,
            (segment_id, start_year, end_year),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Tool 4: obtain raw third-party sales numbers
# ---------------------------------------------------------------------------

def get_third_party_sales(segment_name: str, year: int) -> Optional[float]:
    """
    Return the third-party sales figure (float) for the given segment and year.
    The figure is stored exactly as it appears in the database (units are
    consistent within the database; for this exercise they are millions of
    USD).  If the data point is missing, the function returns None.
    """
    segment_id = get_segment_id(segment_name)
    if segment_id is None:
        return None

    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT third_party_sales
              FROM sales
             WHERE segment_id = ? AND year = ?
            """,
            (segment_id, year),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Convenience utility (NOT a tool): compute growth from raw numbers
# ---------------------------------------------------------------------------

def _compute_growth(start_value: float, end_value: float) -> float:
    """Helper used by tests or higher-level callers; not intended as a tool."""
    if start_value == 0:
        raise ValueError("Start value for growth calculation is zero.")
    return (end_value - start_value) / start_value * 100.0


__all__ = [
    "list_available_segments",
    "get_segment_id",
    "get_growth_percent",
    "get_third_party_sales",
]