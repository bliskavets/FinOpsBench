import sqlite3
from typing import List
from functools import lru_cache

"""
Augmented Tools Layer
=====================
This module exposes a *higher-level* toolbox that sits on top of the
augmented synthetic_finance.db produced by `synthetic_db_generator_augmented.py`.
All SQL is kept internal to encourage agents to interact **only** through the
well-described Python functions below.

The tools have been designed so that an agent must typically chain multiple
calls – e.g. look-up surrogate keys first, then fetch numeric facts – in order
to arrive at the final answer.
"""

DB_PATH = "synthetic_finance.db"  # default location for the database

# ---------------------------------------------------------------------------
# Internal helper – cached connection
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    conn = getattr(_get_conn, "_cached_conn", None)
    if conn is None:
        conn = sqlite3.connect(DB_PATH)
        setattr(_get_conn, "_cached_conn", conn)
    return conn

# ---------------------------------------------------------------------------
# GEOGRAPHY RELATED TOOLS
# ---------------------------------------------------------------------------

def get_geography_id(geo_name: str) -> int:
    """Return the surrogate *geo_id* corresponding to a geography name."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT geo_id FROM geography WHERE lower(name) = lower(?)", (geo_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown geography name: {geo_name}")
    return row[0]


def get_region_group_for_geo(geo_name: str) -> str:
    """Noise helper – fetch the region_group descriptor for a geography."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT region_group FROM geography WHERE lower(name)=lower(?)", (geo_name,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown geography name: {geo_name}")
    return row[0]


def list_geographies_for_segment_date(segment_name: str, as_of: str) -> List[str]:
    """List all geography *names* that have at least one door_snapshot record for
    the given *segment* and *date* (excluding the synthetic worldwide 'Total')."""
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT DISTINCT g.name
        FROM door_snapshot ds
        JOIN geography g  ON g.geo_id = ds.geo_id
        JOIN business_segment s ON s.segment_id = ds.segment_id
        WHERE s.name = ? AND ds.as_of = ? AND lower(g.name) <> 'total'
        """,
        (segment_name, as_of),
    )
    return [r[0] for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# BUSINESS SEGMENT TOOLS
# ---------------------------------------------------------------------------

def get_segment_id(segment_name: str) -> int:
    """Return the surrogate *segment_id* for the given business segment name."""
    cur = _get_conn().cursor()
    cur.execute(
        "SELECT segment_id FROM business_segment WHERE lower(name)=lower(?)",
        (segment_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown business segment: {segment_name}")
    return row[0]


def list_segments() -> List[str]:
    """Return all available business segment names (mostly distraction)."""
    cur = _get_conn().cursor()
    cur.execute("SELECT name FROM business_segment")
    return [r[0] for r in cur.fetchall()]

# ---------------------------------------------------------------------------
# SNAPSHOT NUMERIC FACT TOOLS (core)
# ---------------------------------------------------------------------------

def get_doors_snapshot(geo_id: int, segment_id: int, as_of: str) -> int:
    """Low-level numeric accessor.

    Parameters
    ----------
    geo_id      : int   – surrogate from get_geography_id()
    segment_id  : int   – surrogate from get_segment_id()
    as_of       : str   – ISO-8601 date (YYYY-MM-DD)
    """
    cur = _get_conn().cursor()
    cur.execute(
        """
        SELECT doors FROM door_snapshot
         WHERE geo_id=? AND segment_id=? AND as_of=?
        """,
        (geo_id, segment_id, as_of),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No snapshot for geo_id={geo_id}, segment_id={segment_id}, date={as_of}"
        )
    return row[0]


def get_total_doors_for_segment_date(segment_id: int, as_of: str) -> int:
    """Convenience wrapper that fetches the worldwide *Total* row for a segment/date."""
    total_geo_id = get_geography_id("Total")
    return get_doors_snapshot(total_geo_id, segment_id, as_of)

# ---------------------------------------------------------------------------
# Friendlier (but still multi-hop) composite helpers
# ---------------------------------------------------------------------------

def get_doors_for_geo_segment_by_name(geo_name: str, segment_name: str, as_of: str) -> int:
    """One-liner for convenience. Still implemented on top of the ID helpers so
    an agent may choose whichever abstraction depth it prefers."""
    geo_id = get_geography_id(geo_name)
    segment_id = get_segment_id(segment_name)
    return get_doors_snapshot(geo_id, segment_id, as_of)
