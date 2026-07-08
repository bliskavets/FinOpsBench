"""Collection of domain-specific tools that an agent can call to
retrieve cruise-industry berth statistics.  Tools act as *abstractions* on
 top of the underlying SQLite database so the agent never manipulates SQL
 directly.

All public functions are intended to be used as tools and therefore contain
clear doc-strings that describe their behaviour and arguments.
"""

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# NOTE: The database file is assumed to be generated beforehand by
#       `synthetic_db_generator.py` and located in the current working
#       directory unless an absolute path is provided via the environment
#       variable `CRUISE_DB_PATH`.
import os

_DB_PATH = Path(os.getenv("CRUISE_DB_PATH", "synthetic_finance.db"))

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

def _get_connection() -> sqlite3.Connection:
    """Return a read-only connection to the SQLite database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database file not found at '{_DB_PATH.resolve()}'. "
            "Run `synthetic_db_generator.py` first."
        )
    # `check_same_thread=False` allows the connection to be shared if the agent
    # ends up spawning background threads (some frameworks do this implicitly).
    return sqlite3.connect(str(_DB_PATH), check_same_thread=False)


def _fetch_one(query: str, params: Tuple) -> Optional[int]:
    """Utility to execute *scalar* select queries and return a single value."""
    with _get_connection() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]

###############################################################################
# Public API – TOOLS                                                          #
###############################################################################

def get_weighted_average_global_berths(year: int) -> int:
    """Return the weighted-average supply of berths marketed globally for
    the specified year.

    Arguments
    ---------
    year : int
        Calendar year (e.g. 2013).

    Returns
    -------
    int
        Total number of global cruise berths for the year.  Returns 0 if the
        year is not present in the dataset.
    """
    result = _fetch_one(
        "SELECT global_berths FROM berth_statistics WHERE year = ?;", (year,)
    )
    return int(result) if result is not None else 0


def get_royal_caribbean_total_berths(year: int) -> int:
    """Return Royal Caribbean Cruises Ltd.'s total berths for the given year.

    Arguments
    ---------
    year : int
        Calendar year to query.

    Returns
    -------
    int
        Number of berths operated by Royal Caribbean in the given year. Returns
        0 if the year is not present in the dataset.
    """
    result = _fetch_one(
        "SELECT rccl_berths FROM berth_statistics WHERE year = ?;", (year,)
    )
    return int(result) if result is not None else 0


def list_years_with_data() -> List[int]:
    """Return a sorted list of years for which berth statistics are available."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM berth_statistics ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


# Optional convenience function (still counts as a tool)                      #
###############################################################################

def compute_percentage(company_berths: int, global_berths: int) -> float:
    """Compute the percentage share of *company_berths* relative to *global_berths*.

    The function does *not* fetch any data itself; it purely performs the
    arithmetic step so an agent can chain calls:

    1. obtain the numbers via the query tools
    2. call this helper to derive the percentage
    """
    if global_berths == 0:
        return 0.0
    return company_berths / global_berths * 100
