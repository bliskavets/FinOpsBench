import sqlite3
from typing import List, Optional
from pathlib import Path

# -----------------------------------------------------------------------------
# Helper for obtaining a connection.
# The same helper is reused by every tool so that each tool remains a small,
# single-purpose abstraction instead of exposing SQL directly to the agent.
# -----------------------------------------------------------------------------

def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic finance DB.

    If *db_path* is not supplied, the function looks for a file named
    ``synthetic_finance.db`` in the current working directory.  The connection
    is opened in read-only mode (URI format: file:path?mode=ro) so that tools
    do not mutate the underlying data.  The caller is responsible for closing
    the connection.
    """
    if db_path is None:
        db_path = "synthetic_finance.db"

    # Enforce read-only mode via URI.
    uri_path = f"file:{Path(db_path).as_posix()}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)

# -----------------------------------------------------------------------------
# Tool 1
# -----------------------------------------------------------------------------

def list_available_categories(db_path: Optional[str] = None) -> List[str]:
    """Return a list of all *distinct* collateralized agreement categories.

    This helps an agent discover what categories are stored in the database
    without needing to query raw SQL.  Example result::

        [
            "securities purchased under agreements to resell",
            "securities borrowed",
            ...
        ]
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT category
            FROM collateralized_values
            ORDER BY category ASC;
            """
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Tool 2
# -----------------------------------------------------------------------------

def get_collateralized_amount(category: str, year: int, db_path: Optional[str] = None) -> int:
    """Return the *amount* (in millions of USD) for *category* in *year*.

    Example::

        >>> get_collateralized_amount(
        ...     "securities purchased under agreements to resell", 2012)
        141334

    If the (category, year) pair does not exist, the function raises
    ``ValueError`` so the agent can handle missing data gracefully.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM collateralized_values
            WHERE category = ? AND year = ?;
            """,
            (category, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No entry found for category '{category}' and year {year}.")
        return int(row[0])
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Tool 3
# -----------------------------------------------------------------------------

def calculate_difference(newer_value: int, older_value: int) -> int:
    """Return the numeric difference *newer_value - older_value*.

    This simple arithmetic helper encourages multi-hop reasoning: an agent has
    to first fetch the relevant yearly figures (possibly via several tool
    calls) and *then* compute their difference with this tool rather than
    relying on its own arithmetic capabilities.
    """
    return newer_value - older_value

__all__ = [
    "list_available_categories",
    "get_collateralized_amount",
    "calculate_difference",
]