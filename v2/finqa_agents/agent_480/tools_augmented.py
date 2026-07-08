"""tools_augmented.py – Higher-level abstractions on top of the augmented
synthetic_finance.db produced by synthetic_db_generator_augmented.py.

The file deliberately exposes only coarse-grained helper functions so
that an agent has to call several of them (multi-hop) to arrive at the
final answer.  Direct SQL access is *not* offered.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT to be called by the agent directly)
# ---------------------------------------------------------------------------

DB_PATH = os.environ.get("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(query: str, params: Tuple = ()) -> Optional[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row

# ---------------------------------------------------------------------------
#                        PUBLIC TOOLS FOR THE AGENT                          
# ---------------------------------------------------------------------------

# 1) Discovery helpers -------------------------------------------------------

def list_regions() -> List[str]:
    """Return a list with the names of every region known to the system."""
    rows = _fetchall("SELECT name FROM regions ORDER BY name;")
    return [r[0] for r in rows]


def get_facilities_in_region(region_name: str) -> List[str]:
    """Given a region, list all facility names located there."""
    rows = _fetchall(
        """
        SELECT f.facility_name
          FROM facilities f
          JOIN regions r ON r.region_id = f.region_id
         WHERE r.name = ?
         ORDER BY f.facility_name;
        """,
        (region_name,),
    )
    return [r[0] for r in rows]


def search_facilities_by_keyword(keyword: str) -> List[str]:
    """Return facility names that contain a given keyword (case-insensitive)."""
    like = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT facility_name FROM facilities WHERE lower(facility_name) LIKE ? ORDER BY facility_name;",
        (like,),
    )
    return [r[0] for r in rows]


# 2) Identification helpers --------------------------------------------------

def get_facility_id(facility_name: str) -> Optional[int]:
    """Return the internal numeric identifier for a facility name."""
    row = _fetchone("SELECT facility_id FROM facilities WHERE facility_name = ?;", (facility_name,))
    return row[0] if row else None


# 3) Metric exploration helpers ---------------------------------------------

def list_metrics_for_facility_year(facility_id: int, fiscal_year: int) -> List[str]:
    """List the names of all metrics recorded for a facility in a given year."""
    rows = _fetchall(
        """
        SELECT DISTINCT metric_name
          FROM facility_metrics
         WHERE facility_id = ? AND fiscal_year = ?
         ORDER BY metric_name;
        """,
        (facility_id, fiscal_year),
    )
    return [r[0] for r in rows]


def get_metric_value(facility_id: int, fiscal_year: int, metric_name: str) -> Optional[float]:
    """Return the *value_million* for the specified metric (if any)."""
    row = _fetchone(
        """
        SELECT value_million
          FROM facility_metrics
         WHERE facility_id = ? AND fiscal_year = ? AND metric_name = ?;
        """,
        (facility_id, fiscal_year, metric_name),
    )
    return float(row[0]) if row else None


# 4) Generic math helper -----------------------------------------------------

def calculate_percentage(part: float, whole: float, decimals: int = 1) -> Optional[float]:
    """Return (part / whole) * 100, rounded.  None if inputs invalid."""
    if part is None or whole in (None, 0):
        return None
    return round(part / whole * 100, decimals)


# 5) Distraction helper ------------------------------------------------------

def get_random_metric_summary() -> str:
    """Return a made-up statement summarising a random metric (irrelevant)."""
    row = _fetchone(
        """
        SELECT f.facility_name, metric_name, value_million, fiscal_year
          FROM facility_metrics m
          JOIN facilities f ON f.facility_id = m.facility_id
         ORDER BY RANDOM()
         LIMIT 1;
        """
    )
    if not row:
        return "No data available."
    name, metric, value, year = row
    return (
        f"In {year}, {name} reported {value} million USD for {metric.replace('_', ' ')}."
    )
