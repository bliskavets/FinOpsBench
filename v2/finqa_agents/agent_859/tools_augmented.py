"""
Augmented tool-set for the *containerboard* synthetic finance scenario
=====================================================================
These functions wrap the more elaborate schema produced by
`synthetic_db_generator_augmented.py` and provide **human-readable** entry
points an autonomous agent can call.  No function exposes raw SQL; every
helper only returns a narrow slice of information.

Multi-hop design
----------------
To obtain the required tonnage decrease an agent will typically:
  1. Call `get_segment_id()` to translate the natural-language segment name
     ("external domestic and export customers") into the internal
     `segment_id`.
  2. Call `get_year_id()` twice – once for 2003 and once for 2002 – to get
     the surrogate keys used in the fact table.
  3. Fetch each yearly volume through `get_containerboard_volume()`.
  4. Feed the two numbers into `calculate_absolute_difference()` to derive
     the magnitude of the decrease.

Several *distractor* tools are also present; they operate on tables that are
irrelevant for this particular question but look plausibly useful, thereby
raising the difficulty for an LLM agent.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Module-level constants
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed)
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[int | float | str]:
    """Run *sql* with *params* and return the first column of the first row.

    Returns ``None`` if the query produces no result.
    """
    conn = sqlite3.connect(_DEFAULT_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
    finally:
        conn.close()
    return None if row is None else row[0]


def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    """Return all rows from the SELECT *sql* executed with *params*."""
    conn = sqlite3.connect(_DEFAULT_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools (needed to answer the question)
# ---------------------------------------------------------------------------

def list_customer_segments() -> List[str]:
    """Return the names of all customer segments present in the DB."""
    rows = _query_rows("SELECT segment_name FROM customer_segments ORDER BY segment_name;")
    return [r[0] for r in rows]


def get_segment_id(segment_name: str) -> int:
    """Translate *segment_name* to its surrogate ``segment_id``.

    Raises ValueError if the segment does not exist.
    """
    sql = "SELECT segment_id FROM customer_segments WHERE segment_name = ?;"
    seg_id = _query_single_value(sql, (segment_name,))
    if seg_id is None:
        raise ValueError(f"Unknown customer segment: {segment_name!r}")
    return int(seg_id)


def list_available_years() -> List[int]:
    """Return all fiscal years for which any data is stored."""
    rows = _query_rows("SELECT fiscal_year FROM years ORDER BY fiscal_year;")
    return [r[0] for r in rows]


def get_year_id(year: int) -> int:
    """Translate a fiscal *year* (e.g. 2003) to its surrogate ``year_id``."""
    sql = "SELECT year_id FROM years WHERE fiscal_year = ?;"
    year_id = _query_single_value(sql, (year,))
    if year_id is None:
        raise ValueError(f"Year {year} not found in DB.")
    return int(year_id)


def get_containerboard_volume(year_id: int, segment_id: int) -> int:
    """Return the containerboard sales volume (tons) for the given IDs."""
    sql = (
        "SELECT volume_tons FROM containerboard_sales "
        "WHERE year_id = ? AND segment_id = ?;"
    )
    vol = _query_single_value(sql, (year_id, segment_id))
    if vol is None:
        raise ValueError("No containerboard volume for the provided keys.")
    return int(vol)


def calculate_absolute_difference(a: int | float, b: int | float) -> int | float:
    """Pure-python helper: absolute value of *a − b*."""
    return abs(a - b)

# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not needed for the answer)
# ---------------------------------------------------------------------------

def get_financial_metric(year: int, metric_name: str) -> float:
    """Return *metric_name* for *year* from the `financial_metrics` table.

    Added solely to increase search space; not relevant for the task.
    """
    yid = get_year_id(year)
    sql = (
        "SELECT metric_value FROM financial_metrics "
        "WHERE year_id = ? AND metric_name = ?;"
    )
    value = _query_single_value(sql, (yid, metric_name))
    if value is None:
        raise ValueError("Metric not found.")
    return float(value)


def list_production_facilities() -> List[str]:
    """Return all production facility names (another distractor)."""
    rows = _query_rows("SELECT name FROM production_facilities ORDER BY name;")
    return [r[0] for r in rows]

# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

__all__ = [
    # Core tools
    "list_customer_segments",
    "get_segment_id",
    "list_available_years",
    "get_year_id",
    "get_containerboard_volume",
    "calculate_absolute_difference",
    # Distractors
    "get_financial_metric",
    "list_production_facilities",
]