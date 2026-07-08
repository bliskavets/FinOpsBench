import os
import sqlite3
from typing import Dict, List, Tuple

"""
This module exposes high-level read-only helper functions ("tools") that an agent can use
in order to reason about the synthetic finance database.  The tools purposely abstract
away raw SQL access so that an agent has to combine multiple calls to retrieve the
information that is required to answer the question.
"""

# By default we assume the synthetic database is created in the current working
# directory with this file-name.  The path can be overridden via the environment
# variable `SYNTHETIC_DB_PATH` if desired.
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

def _connect() -> sqlite3.Connection:
    """Return a read-only sqlite3 connection to the synthetic database."""
    # The sqlite3 module itself does not provide an explicit read-only flag for
    # a new database.  We rely on the fact that agents only receive helpers
    # that perform SELECTs and never expose the connection itself.
    return sqlite3.connect(_DB_PATH)

###############################################################################
# Tools available to the agent                                                #
###############################################################################

def get_site_count(year: int, geography: str) -> int:
    """Return the number of new sites (acquired or constructed) for the given
    geography in the specified year.

    Geography values follow those present in the data such as "domestic" or
    "international".
    """
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT count FROM new_sites
        WHERE year = ? AND LOWER(geography) = LOWER(?)
        """,
        (year, geography),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for year={year}, geography={geography}")
    return row[0]


def list_available_geographies() -> List[str]:
    """Return a list of all geography categories present in the database."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT geography FROM new_sites ORDER BY geography;")
    results = [row[0] for row in cur.fetchall()]
    conn.close()
    return results


def get_site_counts_for_year(year: int) -> Dict[str, int]:
    """Return a mapping {geography -> count} for all geographies in a given year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT geography, count FROM new_sites WHERE year = ?;",
        (year,),
    )
    rows: List[Tuple[str, int]] = cur.fetchall()
    conn.close()
    return {geo: cnt for geo, cnt in rows}

###############################################################################
# All callables that should be visible to the agent go into __all__           #
###############################################################################

__all__ = [
    "get_site_count",
    "list_available_geographies",
    "get_site_counts_for_year",
]