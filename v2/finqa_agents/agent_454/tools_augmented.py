"""tools_augmented.py
Augmented toolset for cruise-industry berth analytics.  These tools expose
higher-level, *domain* operations to an autonomous agent while hiding direct
SQL access.  They are built to operate on the augmented SQLite database
produced by `synthetic_db_generator_augmented.py`.

An agent can chain several tools to compute complex answers such as:
1. Resolve the numeric identifier of a given cruise line.
2. Retrieve that company’s berth capacity for a target year.
3. Obtain the worldwide berth total for the same year (derived through
   aggregation over regions).
4. Use a pure-arithmetic helper to convert the numbers into a percentage.

Multiple auxiliary tools are included on purpose—they may look relevant yet be
red-herrings for the particular question at hand, thereby increasing the
search space and difficulty.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

###############################################################################
# Internal helpers (NOT exposed as agent tools)                               #
###############################################################################

_DB_PATH = Path(os.getenv("CRUISE_DB_PATH", "synthetic_finance.db"))


def _get_conn() -> sqlite3.Connection:
    """Return a read-only SQLite connection to the synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database not found at {_DB_PATH.resolve()}. "
            "Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(str(_DB_PATH), check_same_thread=False)


###############################################################################
# TOOL DEFINITIONS                                                            #
###############################################################################

# NOTE: Each public function is intended to be registered as a *tool* for the
#       agent.  Doc-strings therefore describe input arguments and return
#       types in everyday language rather than technical SQL jargon.

def list_companies() -> List[str]:
    """Return an alphabetically sorted list with the names of all cruise lines
    present in the database."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM companies ORDER BY name COLLATE NOCASE;")
        return [row[0] for row in cur.fetchall()]


def get_company_id(company_name: str) -> Optional[int]:
    """Look up a company’s internal identifier.

    Arguments
    ---------
    company_name : str
        The exact or case-insensitive name of the cruise company, e.g.
        "Royal Caribbean Cruises Ltd.".

    Returns
    -------
    Optional[int]
        The numeric *company_id* if found, otherwise *None*.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT company_id FROM companies WHERE LOWER(name) = LOWER(?);",
            (company_name,),
        )
        row = cur.fetchone()
        return None if row is None else row[0]


def get_company_berths(company_id: int, year: int) -> int:
    """Return the berth capacity recorded for a specific cruise line in a given
    calendar year.

    The value corresponds to the number of beds ("berths") the company had in
    its fleet that year.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT berths
            FROM   company_berths
            WHERE  company_id = ? AND year = ?;
            """,
            (company_id, year),
        )
        row = cur.fetchone()
        return 0 if row is None else row[0]


def list_regions() -> List[str]:
    """Return the names of all geographical regions tracked in the database."""
    with _get_conn() as conn:
        cur = conn.execute("SELECT name FROM regions ORDER BY region_id;")
        return [r[0] for r in cur.fetchall()]


def get_region_berths(region_name: str, year: int) -> int:
    """Retrieve the number of berths allocated to *region_name* in *year*.

    This information is *not* directly needed for the headline question but
    is useful for tasks involving regional breakdowns.  It can also distract
    the agent if mis-used.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT rb.berths
            FROM   region_berths rb
            JOIN   regions r USING(region_id)
            WHERE  LOWER(r.name) = LOWER(?) AND rb.year = ?;
            """,
            (region_name, year),
        )
        row = cur.fetchone()
        return 0 if row is None else row[0]


def get_total_global_berths(year: int) -> int:
    """Return the worldwide weighted-average berth capacity for *year*.

    The figure is computed by summing the berths across all regions stored in
    the *region_berths* table.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT SUM(berths) FROM region_berths WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return 0 if row is None else row[0]


def compute_percentage(part: int | float, whole: int | float) -> float:
    """Return *part* expressed as a percentage of *whole* (0-100 range).

    If *whole* is zero, the function returns 0.0 to avoid division errors.
    """
    if whole == 0:
        return 0.0
    return (part / whole) * 100.0

# ---------------------------------------------------------------------------
# Additional *decoy* tool to increase branching factor                       #
# ---------------------------------------------------------------------------

def get_average_company_berths(year: int) -> float:
    """Return the mean berth count across *all* cruise lines for the given year.

    This statistic is *not* required for the target question but can mislead a
    naive strategy.
    """
    with _get_conn() as conn:
        cur = conn.execute(
            "SELECT AVG(berths) FROM company_berths WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return 0.0 if row is None else row[0]
