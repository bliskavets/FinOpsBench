import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Location of the database produced by `synthetic_db_generator_augmented.py`
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper – read-only SQLite connection
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[Path] = None):
    """Return a **read-only** SQLite connection (auto-committed)."""
    if db_path is None:
        db_path = _DB_PATH
    uri = f"file:{db_path.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Segment-level discovery helpers (add an extra hop for the agent)
# ---------------------------------------------------------------------------

def list_reporting_units_by_segment(segment_name: str) -> List[str]:
    """Return *all* reporting-unit names that belong to a given segment."""
    sql = (
        """
        SELECT ru.name
        FROM reporting_units ru
        JOIN segments s ON ru.segment_id = s.segment_id
        WHERE s.name = ?
        ORDER BY ru.name COLLATE NOCASE
        """
    )
    with _connect() as conn:
        rows = conn.execute(sql, (segment_name,)).fetchall()
    return [r[0] for r in rows]


def get_segment_name_for_unit(unit_name: str) -> str:
    """Return the segment to which a reporting unit belongs."""
    sql = (
        """
        SELECT s.name
        FROM reporting_units ru
        JOIN segments s ON ru.segment_id = s.segment_id
        WHERE ru.name = ?
        """
    )
    with _connect() as conn:
        row = conn.execute(sql, (unit_name,)).fetchone()
    if row is None:
        raise ValueError(f"Unknown reporting unit: {unit_name}")
    return row[0]

# ---------------------------------------------------------------------------
# Impairment-event discovery helpers
# ---------------------------------------------------------------------------

def get_impairment_event_dates(unit_name: str, only_positive: bool = False) -> List[str]:
    """List ISO-8601 dates of *recorded* impairment events for a unit.

    Parameters
    ----------
    unit_name : str
        Human-readable reporting-unit name.
    only_positive : bool, optional
        If *True*, only return events where an impairment charge > 0 was
        recorded.  Defaults to *False* (return all events, including those with
        zero charge).
    """
    comparator = "> 0" if only_positive else ">= 0"
    sql = (
        f"""
        SELECT ie.event_date
        FROM impairment_events ie
        JOIN reporting_units ru ON ie.unit_id = ru.unit_id
        WHERE ru.name = ? AND ie.impairment_charge_millions {comparator}
        ORDER BY ie.event_date
        """
    )
    with _connect() as conn:
        rows = conn.execute(sql, (unit_name,)).fetchall()
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Atomic retrieval helpers for a *single* impairment event
# ---------------------------------------------------------------------------

def get_impairment_charge(unit_name: str, event_date: str) -> int:
    """Return the impairment charge (in millions USD)."""
    sql = (
        """
        SELECT ie.impairment_charge_millions
        FROM impairment_events ie
        JOIN reporting_units ru ON ie.unit_id = ru.unit_id
        WHERE ru.name = ? AND ie.event_date = ?
        """
    )
    with _connect() as conn:
        row = conn.execute(sql, (unit_name, event_date)).fetchone()
    if row is None:
        raise ValueError("No matching impairment event found.")
    return int(row[0])


def get_remaining_goodwill(unit_name: str, event_date: str) -> int:
    """Return the post-impairment goodwill balance (in millions USD)."""
    sql = (
        """
        SELECT ie.remaining_goodwill_millions
        FROM impairment_events ie
        JOIN reporting_units ru ON ie.unit_id = ru.unit_id
        WHERE ru.name = ? AND ie.event_date = ?
        """
    )
    with _connect() as conn:
        row = conn.execute(sql, (unit_name, event_date)).fetchone()
    if row is None:
        raise ValueError("No matching impairment event found.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Business-logic helper (no DB access) – keeps the interface identical to the
# basic environment so plans remain portable.
# ---------------------------------------------------------------------------

def compute_pre_impairment_goodwill(impairment_charge_millions: int, remaining_goodwill_millions: int) -> int:
    """Pre-impairment goodwill = charge recognised + goodwill remaining."""
    return impairment_charge_millions + remaining_goodwill_millions

# ---------------------------------------------------------------------------
# Additional (distractor) tools – these are *not* needed for the optimal plan,
# but are exported to enlarge the action space and introduce potential traps.
# ---------------------------------------------------------------------------

def get_total_impairment_for_unit(unit_name: str) -> int:
    """Return the *cumulative* impairment charge recorded across *all* events
    for a given unit.  Not required for the target question, can mislead.
    """
    sql = (
        """
        SELECT SUM(ie.impairment_charge_millions)
        FROM impairment_events ie
        JOIN reporting_units ru ON ie.unit_id = ru.unit_id
        WHERE ru.name = ?
        """
    )
    with _connect() as conn:
        row = conn.execute(sql, (unit_name,)).fetchone()
    return int(row[0] or 0)
