import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

"""
This file defines the PUBLIC tools available to an agent when working with the
augmented synthetic_finance.db database produced by
synthetic_db_generator_augmented.py.

The schema is intentionally normalized across several tables.  The tools below
expose information in small, composable chunks so that an agent must perform
multiple calls (multi-hop reasoning) in order to retrieve all of the data
necessary to answer the question.

Nothing in this file discloses the ground-truth answer.  Some of the tools are
potentially misleading (decoys) but still factually correct – they simply do
not help for the specific query at hand.
"""

# ---------------------------------------------------------------------------
# Database path helper
# ---------------------------------------------------------------------------

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# INTERNAL HELPERS (not intended to be used directly by an LLM – they are
# prefixed with an underscore to signal private use).
# ---------------------------------------------------------------------------

def _connect():
    """Return a sqlite3 connection with foreign-keys enforced."""
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _fetchone(query: str, params: Tuple) -> Optional[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (documented for the agent)
# ---------------------------------------------------------------------------

def list_reporting_dates() -> List[str]:
    """Return all distinct reporting dates available in the database, formatted
    as ISO strings (YYYY-MM-DD).  Order is ascending."""
    rows = _fetchall("SELECT report_date FROM reporting_dates ORDER BY report_date ASC", ())
    return [r[0] for r in rows]


def list_facility_types() -> List[str]:
    """Return the set of facility-type names present in the database.
    Example: ["owned", "leased", "joint venture"]."""
    rows = _fetchall("SELECT name FROM facility_types ORDER BY name ASC")
    return [r[0] for r in rows]


def list_regions() -> List[str]:
    """Return the set of geographic region names represented in the database.
    Example: ["United States", "Europe", ...]."""
    rows = _fetchall("SELECT name FROM regions ORDER BY name ASC")
    return [r[0] for r in rows]


def get_record_ids(facility_type: str, region: str, report_date: str) -> List[int]:
    """Return the row-ids in the facilities table that match the given
    (facility_type, region, report_date) triple.  Multiple records can exist
    in principle, so a list of integers is returned (possibly empty)."""
    query = (
        """
        SELECT f.id
        FROM facilities f
        JOIN facility_types t ON t.id = f.type_id
        JOIN regions r ON r.id = f.region_id
        JOIN reporting_dates d ON d.id = f.date_id
        WHERE t.name = ? AND r.name = ? AND d.report_date = ?
        """
    )
    rows = _fetchall(query, (facility_type, region, report_date))
    return [r[0] for r in rows]


def get_square_feet_by_record(record_id: int) -> float:
    """Given a facilities.id, return the stored square footage (millions)."""
    row = _fetchone("SELECT square_ft_mil FROM facilities WHERE id = ?", (record_id,))
    return float(row[0]) if row else 0.0


def sum_square_feet(record_ids: List[int]) -> float:
    """Utility helper that sums the square footage associated with the provided
    record identifiers.  Returns 0.0 if the list is empty."""
    if not record_ids:
        return 0.0
    placeholders = ",".join("?" for _ in record_ids)
    query = f"SELECT SUM(square_ft_mil) FROM facilities WHERE id IN ({placeholders})"
    row = _fetchone(query, tuple(record_ids))
    return float(row[0]) if row and row[0] is not None else 0.0


def format_percentage(numerator: float, denominator: float) -> str:
    """Convert a ratio into a percentage string rounded to the nearest whole
    number, e.g. 0.561 -> "56%".  Raises if denominator is zero."""
    if denominator == 0:
        raise ValueError("Cannot compute percentage with zero denominator")
    pct = round((numerator / denominator) * 100)
    return f"{int(pct)}%"

# ---------------------------------------------------------------------------
# DECOY / POTENTIALLY MISLEADING TOOLS (still correct but irrelevant)
# ---------------------------------------------------------------------------

def get_latest_square_feet(facility_type: str, region: str) -> float:
    """Return the square footage for the MOST RECENT reporting date available
    for the given (facility_type, region) combination.  Useful for trend
    analysis but *not* necessarily for historical point-in-time questions.
    If multiple dates share the latest timestamp, their values are summed."""
    # Determine latest date id first
    row = _fetchone(
        """
        SELECT MAX(d.report_date)
        FROM facilities f
        JOIN facility_types t ON t.id = f.type_id
        JOIN regions r    ON r.id = f.region_id
        JOIN reporting_dates d ON d.id = f.date_id
        WHERE t.name = ? AND r.name = ?
        """,
        (facility_type, region),
    )
    if not row or row[0] is None:
        return 0.0
    latest_date = row[0]
    rec_ids = get_record_ids(facility_type, region, latest_date)
    return sum_square_feet(rec_ids)
