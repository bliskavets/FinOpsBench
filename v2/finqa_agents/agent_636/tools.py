import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _get_connection(db_path: str = DB_PATH):
    """Helper to obtain a read-only SQLite connection to the synthetic finance DB."""
    # SQLite does not truly support read-only from the Python stdlib; this is a simple helper
    return sqlite3.connect(db_path)


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_obligation_names() -> List[str]:
    """Return the list of all obligation names available in the database.

    Example:
        >>> list_obligation_names()
        ['operating lease obligations', 'capital purchase obligations', ...]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM obligations ORDER BY id ASC;")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_obligation_id_by_name(partial_name: str) -> Optional[int]:
    """Return the internal database id for an obligation whose name contains
    the provided *partial_name* case-insensitively.

    If no match is found, returns None.
    If multiple matches exist, the FIRST one in alphabetical order is returned.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id FROM obligations
            WHERE LOWER(name) LIKE LOWER(?)
            ORDER BY name ASC
            LIMIT 1;
            """,
            (f"%{partial_name}%",),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_obligation_total_by_id(obligation_id: int) -> Optional[float]:
    """Given an obligation *id*, return its *total* contractual amount (in millions).

    If the id does not exist, returns None.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total FROM obligations WHERE id = ?;",
            (obligation_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def get_overall_total_contractual_obligations() -> float:
    """Return the total amount that represents *all* contractual obligations.

    This tool simply retrieves the row whose name is 'total'.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT total FROM obligations WHERE LOWER(name) = 'total';"
        )
        row = cur.fetchone()
        if row is None:
            # Fallback: compute the sum across rows if the explicit 'total' row is missing.
            cur.execute("SELECT SUM(total) FROM obligations;")
            row = cur.fetchone()
    return row[0]