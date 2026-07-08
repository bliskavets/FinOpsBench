"""tools.py
----------------------------------------------------------------------
High-level helper functions ("tools") that an autonomous agent can call
in order to reason over the synthetic_finance.db database without having
raw SQL access.  Each tool is a thin, well-documented abstraction that
hides the database details and returns native Python objects that are
convenient for further reasoning.
----------------------------------------------------------------------
NOTE:
    * The underlying database is created by synthetic_db_generator.py and
      is expected to live at the default location: ``synthetic_finance.db``.
    * All look-ups are case-insensitive for convenience.
    * All subscriber / viewer counts are expressed in **millions** and
      returned as Python ``int``.
----------------------------------------------------------------------
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# -------------------------------------------------------------------
# Constants / configuration
# -------------------------------------------------------------------
DB_PATH: Path = Path("synthetic_finance.db")

# -------------------------------------------------------------------
# Internal helper
# -------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    """Return a *new* sqlite3 connection to the finance DB (read-only)."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure to run "
            "synthetic_db_generator.py before using the tools."
        )
    # By default SQLite connections are read-write; we open it in read-only
    # mode for safety. URI syntax is used to achieve this.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# -------------------------------------------------------------------
# Public tool functions
# -------------------------------------------------------------------

def get_services_by_distribution(distribution_type: str) -> List[str]:
    """Return **all** television service names that match a given distribution type.

    Parameters
    ----------
    distribution_type : str
        The distribution type to filter by, e.g. ``"pay"``, ``"fta"`` or
        ``"broadcast"``.  The comparison is case-insensitive.

    Returns
    -------
    List[str]
        A list of service names (strings) that use the requested
        distribution method.  If no services match, an empty list is
        returned.
    """
    query = (
        "SELECT name FROM tv_services WHERE LOWER(distribution_type) = LOWER(?)"
    )
    with _get_connection() as conn:
        cursor = conn.execute(query, (distribution_type,))
        rows = cursor.fetchall()
    # rows is a list of 1-tuples -> extract first element of each
    return [row[0] for row in rows]


def get_subscribers_for_service(service_name: str) -> int:
    """Return the subscriber / viewer count (in millions) for a TV service.

    Parameters
    ----------
    service_name : str
        The *exact* name (case-insensitive) of the television service whose
        subscriber figure is requested, e.g. ``"Discovery HD World"``.

    Returns
    -------
    int
        Number of subscribers / viewers in **millions**.  If the service is
        not found, a ``ValueError`` is raised.
    """
    query = """
        SELECT subs_viewers_mln
        FROM tv_services
        WHERE LOWER(name) = LOWER(?)
    """
    with _get_connection() as conn:
        cursor = conn.execute(query, (service_name,))
        row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Service '{service_name}' not found in database.")
    return int(row[0])


# Optional: expose all tools in a dict (useful for some agent frameworks)
TOOLS = {
    "get_services_by_distribution": get_services_by_distribution,
    "get_subscribers_for_service": get_subscribers_for_service,
}
