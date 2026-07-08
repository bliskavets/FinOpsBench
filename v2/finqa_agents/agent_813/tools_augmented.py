"""tools_augmented.py – High-level interface over the *augmented* synthetic_finance.db

The database schema (see synthetic_db_generator_augmented.py) is relational:

    segments(id, name, active)
    floor_space(id, segment_id, year, component, square_ft)

Each combination (segment, year, component) is stored as **one row**.  No
pre-computed totals exist, therefore most answers require *aggregation*.
This module purposefully exposes only *read-only* helper functions and hides
SQL details from the outside world.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Optional

_DB_PATH = Path("synthetic_finance.db")
_COMPONENTS = ("owned", "leased", "gov_owned")

###############################################################################
# Internal helpers (NOT exposed as tools)                                     #
###############################################################################

def _ensure_db() -> None:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The SQLite database 'synthetic_finance.db' is missing. "
            "Run synthetic_db_generator_augmented.py first."
        )


def _fetchone(query: str, params: tuple = ()) -> Optional[float]:
    _ensure_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return None if row is None else row[0]


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    _ensure_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

###############################################################################
# Public tools                                                                #
###############################################################################

def list_components() -> List[str]:
    """Return the canonical list of floor-space components."""
    # constant, no DB access needed
    return list(_COMPONENTS)


def list_segments_for_year(year: int) -> List[str]:
    """Return *active* business segments that have data for the given year."""
    rows = _fetchall(
        """
        SELECT DISTINCT s.name
        FROM segments AS s
        JOIN floor_space AS f ON f.segment_id = s.id
        WHERE f.year = ? AND s.active = 1
        ORDER BY s.name COLLATE NOCASE
        """,
        (year,),
    )
    return [r[0] for r in rows]


def list_years_for_segment(segment: str) -> List[int]:
    """Return years for which the given segment has any recorded data."""
    rows = _fetchall(
        """
        SELECT DISTINCT year
        FROM floor_space AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE LOWER(s.name) = LOWER(?)
        ORDER BY year
        """,
        (segment,),
    )
    return [int(r[0]) for r in rows]


def get_component_square_footage(segment: str, year: int, component: str) -> float:
    """Return the square-footage for a single (segment, year, component).

    Example:
        >>> get_component_square_footage("Missiles and Fire Control", 2013, "leased")
        5.1
    """
    if component not in _COMPONENTS:
        raise ValueError(f"Component must be one of {_COMPONENTS!r}")

    val = _fetchone(
        """
        SELECT square_ft
        FROM floor_space AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE LOWER(s.name) = LOWER(?) AND year = ? AND component = ?
        """,
        (segment, year, component),
    )
    if val is None:
        raise ValueError(
            f"No data for segment={segment!r}, year={year}, component={component!r}"
        )
    return float(val)


def get_segment_total_square_footage(segment: str, year: int) -> float:
    """Return the *total* square-footage for a segment in a given year.

    Internally this sums the three sub-components.  An agent could perform the
    summation itself via `get_component_square_footage`, but this convenience
    shortcut exists – choosing between the two paths is left to the agent.
    """
    total = _fetchone(
        """
        SELECT SUM(square_ft)
        FROM floor_space AS f
        JOIN segments AS s ON s.id = f.segment_id
        WHERE LOWER(s.name) = LOWER(?) AND year = ?
        """,
        (segment, year),
    )
    if total is None:
        raise ValueError(f"No floor-space data for segment {segment!r} in {year}")
    return float(total)


def compute_company_total_for_year(year: int) -> float:
    """Return the *aggregate* square-footage across *all* segments for a year."""
    total = _fetchone(
        """
        SELECT SUM(square_ft)
        FROM floor_space
        WHERE year = ?
        """,
        (year,),
    )
    if total is None:
        raise ValueError(f"No floor-space records found for year {year}")
    return float(total)


# A deliberately *distracting* helper that produces a meaningless KPI.
# It may tempt an incautious agent to waste calls on it.
###############################################################################

def compute_utilisation_index(segment: str, year: int) -> float:
    """Return a fake utilisation metric (pure noise for this task)."""
    owned = get_component_square_footage(segment, year, "owned")
    leased = get_component_square_footage(segment, year, "leased")
    gov = get_component_square_footage(segment, year, "gov_owned")
    # Completely arbitrary formula – NOT useful for the question at hand.
    return round((owned * 0.2 + leased * 0.5 + gov * 0.3) / 10.0, 3)

###############################################################################
# Public interface
###############################################################################

__all__ = [
    "list_components",
    "list_segments_for_year",
    "list_years_for_segment",
    "get_component_square_footage",
    "get_segment_total_square_footage",
    "compute_company_total_for_year",
    "compute_utilisation_index",  # noisy / irrelevant
]
