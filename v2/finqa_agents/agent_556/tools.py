import sqlite3
from typing import List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # Every tool will connect to the same DB file

# ---------------------------------------------------------------------------
# Low-level helper (internal – NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Executes a read-only SELECT query against the finance DB and returns rows."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# TOOLS – the agent will see these docstrings
# ---------------------------------------------------------------------------

def list_facilities_by_ownership(ownership_status: str) -> List[str]:
    """
    Return a list of distribution facility locations that match the requested
    ownership status.  The argument `ownership_status` should be either
    "owned" or "leased" (case-insensitive).  Only the location names are
    returned – additional details (square footage, etc.) are *not* included
    here.
    Example:
        >>> list_facilities_by_ownership("leased")
        ["hagerstown maryland ( b )", "lakewood washington"]
    """
    ownership_status = ownership_status.lower().strip()
    rows = _fetch_all(
        """
        SELECT DISTINCT location
        FROM distribution_facilities
        WHERE lower(ownership) = ?
        ORDER BY location
        """,
        (ownership_status,),
    )
    return [row[0] for row in rows]


def get_square_footage(location: str) -> Optional[int]:
    """
    Given the *exact* location name of a facility, return its square footage
    as an integer.  If the location cannot be found, the function returns
    None.  Note that if multiple rows share the same location (for example,
    an owned and a leased extension of the same centre), this function will
    return the *sum* of square footage across all rows for that location.
    """
    rows = _fetch_all(
        """
        SELECT square_footage
        FROM distribution_facilities
        WHERE location = ?
        """,
        (location,),
    )
    if not rows:
        return None
    return sum(r[0] for r in rows)


__all__ = [
    "list_facilities_by_ownership",
    "get_square_footage",
]