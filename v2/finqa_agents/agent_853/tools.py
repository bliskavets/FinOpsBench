import os
import sqlite3
from typing import List, Tuple

"""
A lightweight abstraction layer over the synthetic_finance.db database that
helps an agent reason about the composition of storage-related assets.  Each
utility function is intentionally narrow so that answering the question
requires composing multiple calls (multi-hop reasoning).

The location of the SQLite file may be controlled via the environment
variable ``SYNTHETIC_DB_PATH``; if unset we default to the conventional
filename ``synthetic_finance.db`` in the current working directory.
"""

_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Internal helper that opens a *read-only* connection to the DB."""
    # Using URI with immutable=1 prevents accidental writes.
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Core tools that are *necessary* to compute the final answer
# ---------------------------------------------------------------------------

def list_available_facility_types() -> List[str]:
    """Return a list of all distinct facility types tracked in the database."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT facility_type FROM facility_counts ORDER BY facility_type")
        return [row[0] for row in cur.fetchall()]


def get_facility_count(facility_type: str) -> int:
    """Return the numeric count of facilities for the given *facility_type*.

    Example: ``get_facility_count("Liquids Terminals") -> 52``
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """SELECT facility_count FROM facility_counts
                   WHERE LOWER(facility_type) = LOWER(?)""",
            (facility_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown facility type: {facility_type}")
        return int(row[0])


def get_total_facility_count() -> int:
    """Return the total number of storage-related facilities (all types)."""
    with _get_connection() as conn:
        cur = conn.execute("SELECT SUM(facility_count) FROM facility_counts")
        (total,) = cur.fetchone()
        return int(total)


# ---------------------------------------------------------------------------
# Supplemental (distractor) tools — *not* required to solve the task but add
# richness to the environment.  Agents may, however, find them useful for
# exploration.
# ---------------------------------------------------------------------------

def get_capacity_for_type(facility_type: str) -> float:
    """Return the aggregate capacity (in MMBbl) of the given facility type."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT capacity_mmbbl FROM facility_counts WHERE LOWER(facility_type)=LOWER(?)",
            (facility_type,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown facility type: {facility_type}")
        return float(row[0])


def list_facilities_with_min_capacity(min_mmbbl: float) -> List[Tuple[str, float]]:
    """Return (facility_type, capacity) pairs whose capacity >= *min_mmbbl*."""
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT facility_type, capacity_mmbbl FROM facility_counts WHERE capacity_mmbbl >= ?",
            (min_mmbbl,),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
