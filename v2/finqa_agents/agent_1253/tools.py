import sqlite3
from pathlib import Path
from typing import List, Tuple

# Default path to the SQLite DB.  All helper functions will use this unless the
# caller overrides the path via the optional ``db_path`` argument.
DEFAULT_DB_PATH = Path("synthetic_finance.db")


def _open_conn(db_path: Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Internal helper that opens a read-only SQLite connection (URI mode)."""
    # Use URI so we can open in read-only mode to be safe.
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Public tools that an autonomous agent can call.
# ---------------------------------------------------------------------------

def list_available_space_types(db_path: Path = DEFAULT_DB_PATH) -> List[str]:
    """Return all distinct space types that have lease information in the DB.

    Example: ["retail", "office", "warehouse"]
    """
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT space_type FROM lease_terms ORDER BY space_type")
        return [row[0] for row in cur.fetchall()]


def get_min_max_lease_years(space_type: str, db_path: Path = DEFAULT_DB_PATH) -> Tuple[int, int]:
    """Retrieve the shortest and longest lease terms (in years) for the given space type.

    Parameters
    ----------
    space_type : str
        The type of leased space (e.g., "retail").  Case-insensitive.

    Returns
    -------
    tuple (min_years, max_years)
        Two integers corresponding to the minimum and maximum lease duration.
    """
    with _open_conn(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT min_years, max_years
              FROM lease_terms
             WHERE LOWER(space_type) = LOWER(?)
            """,
            (space_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No lease information found for space type '{space_type}'.")
        return int(row[0]), int(row[1])
