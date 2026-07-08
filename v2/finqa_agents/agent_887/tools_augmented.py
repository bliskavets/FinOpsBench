import os
import sqlite3
from typing import List, Tuple, Dict

"""
Extended toolset for interacting with the augmented airline-fleet database
created by `synthetic_db_generator_augmented.py`.

We purposefully expose only LOW-LEVEL primitives so that answering even a
seemingly simple question (e.g. "What is the 2016 net change for the
mainline fleet?") requires multiple tool invocations and therefore
multi-hop reasoning.

Database recap (simplified):
  • fleet_categories(id, name)
  • event_categories(id, name)
  • yearly_events(id, year, fleet_cat_id, event_cat_id, note)
  • event_details(event_id, aircraft_type, count)

The ground-truth answer (−16) is obtainable by:
  1. Translating human labels ("mainline", "delivery") to surrogate keys.
  2. Locating the yearly_events rows for 2016 / mainline / delivery &
     the same for retirement.
  3. Summing the counts in event_details for each row.
  4. Computing deliveries − retirements.

None of the helper functions below performs step 4 so that an agent must
compose them.
"""

# ---------------------------------------------------------------------------
# Environment configuration
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helpers (private)
# ---------------------------------------------------------------------------

def _connect():
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"SQLite database not found at '{_DB_PATH}'. "
            "Run the corresponding generator before using the tools."
        )
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = lambda cur, row: row  # return tuples
    return conn


def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()


def _fetchone(sql: str, params: Tuple = ()):  # type: ignore
    rows = _fetchall(sql, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Public Tools (documented, meant to be called by agents)
# ---------------------------------------------------------------------------

# 1) Taxonomy helpers --------------------------------------------------------

def list_fleet_categories() -> List[str]:
    """Return all fleet category names (e.g. ["mainline", "regional"].)"""
    rows = _fetchall("SELECT name FROM fleet_categories ORDER BY name;")
    return [r[0] for r in rows]


def list_event_categories() -> List[str]:
    """Return all event category names (delivery, retirement, etc.)."""
    rows = _fetchall("SELECT name FROM event_categories ORDER BY name;")
    return [r[0] for r in rows]


# 2) Key-resolution helpers --------------------------------------------------

def get_fleet_category_id(fleet_name: str) -> int:
    """Translate a fleet name (case-insensitive) to its internal id."""
    row = _fetchone(
        "SELECT id FROM fleet_categories WHERE lower(name)=lower(?);", (fleet_name,)
    )
    if row is None:
        raise ValueError(f"Unknown fleet category: {fleet_name}")
    return row[0]


def get_event_category_id(event_name: str) -> int:
    """Translate an event name (case-insensitive) to its internal id."""
    row = _fetchone(
        "SELECT id FROM event_categories WHERE lower(name)=lower(?);", (event_name,)
    )
    if row is None:
        raise ValueError(f"Unknown event category: {event_name}")
    return row[0]


# 3) Yearly event discovery --------------------------------------------------

def get_event_ids(year: int, fleet_name: str, event_name: str) -> List[int]:
    """
    Return the IDs of *yearly_events* rows matching the criteria. Multiple rows
    may exist (e.g., when data gets split for organisational reasons).
    """
    fid = get_fleet_category_id(fleet_name)
    eid = get_event_category_id(event_name)
    rows = _fetchall(
        """
        SELECT id FROM yearly_events
         WHERE year=? AND fleet_cat_id=? AND event_cat_id=?
        ORDER BY id;
        """,
        (year, fid, eid),
    )
    return [r[0] for r in rows]


# 4) Event detail interrogation ---------------------------------------------

def get_event_detail_breakdown(event_id: int) -> List[Tuple[str, int]]:
    """Return (aircraft_type, count) for a specific yearly_events row."""
    rows = _fetchall(
        "SELECT aircraft_type, count FROM event_details WHERE event_id=?;", (event_id,)
    )
    return [(r[0], r[1]) for r in rows]


def get_event_total_count(event_id: int) -> int:
    """Return the SUM(count) for a given yearly_events row."""
    row = _fetchone(
        "SELECT COALESCE(SUM(count),0) FROM event_details WHERE event_id=?;", (event_id,)
    )
    return int(row[0]) if row else 0


# 5) Convenience (one-hop) aggregations -------------------------------------

def get_total_count_for(year: int, fleet_name: str, event_name: str) -> int:
    """
    Convenience wrapper that aggregates *event_details* for all yearly_events
    rows matching (year, fleet, event).
    """
    ids = get_event_ids(year, fleet_name, event_name)
    return sum(get_event_total_count(eid) for eid in ids)


# 6) Distractor / informational tools ---------------------------------------

def get_average_fleet_age(fleet_name: str) -> float:
    """Return a fabricated average age for the supplied fleet (irrelevant)."""
    # Random but deterministic stub values to distract the agent
    stub = {"mainline": 10.3, "regional": 8.4}
    if fleet_name.lower() not in stub:
        raise ValueError("Unknown fleet name for age computation.")
    return stub[fleet_name.lower()]


def list_aircraft_types_for_event(event_id: int) -> List[str]:
    """Return aircraft types (no counts) involved in a yearly event."""
    rows = _fetchall(
        "SELECT DISTINCT aircraft_type FROM event_details WHERE event_id=? ORDER BY aircraft_type;",
        (event_id,),
    )
    return [r[0] for r in rows]
