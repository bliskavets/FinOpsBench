"""
tools_augmented.py
------------------
A richer set of tools that work with the *augmented* SQLite finance database
created by `synthetic_db_generator_augmented.py`.

Only high-level, human–readable helpers are exposed – there is **no** direct SQL
access for the agent.  The functions are intentionally granular so that an
agent must compose several of them (multi-hop reasoning) to arrive at the
final answer.

The tools are divided conceptually in two groups – but **NO** such grouping is
exposed to the agent:
    1. Fleet-related helpers that are actually useful for answering the
       question about the residential vs. large-container ratio.
    2. Distractor helpers that surface data from irrelevant tables; they may
       lure unsophisticated agents down the wrong path, thereby increasing the
       environment complexity.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Optional

DB_PATH = "synthetic_finance.db"  # default path used by the DB generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a SELECT query and return *all* rows as a list of tuples."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetch_one(query: str, params: Tuple = ()) -> Optional[Tuple]:
    """Run a SELECT query that is expected to yield exactly one row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public fleet-related tools (USEFUL)
# ---------------------------------------------------------------------------

def list_business_units() -> List[str]:
    """Return the *names* of every business unit present in the company."""
    rows = _fetch_all("SELECT unit_name FROM business_units ORDER BY unit_id;")
    return [r[0] for r in rows]


def list_fleet_lines() -> List[str]:
    """Return all fleet line names (e.g., 'residential', 'large-container')."""
    rows = _fetch_all("SELECT line_name FROM fleet_lines ORDER BY line_id;")
    return [r[0] for r in rows]


def get_vehicle_count_for_unit(unit_name: str, line_name: str) -> Optional[int]:
    """Return the vehicle count for *unit_name* & *line_name* combination.

    If the pair does not exist, ``None`` is returned to signal absence of data.
    """
    row = _fetch_one(
        """
        SELECT fi.vehicle_count
        FROM fleet_inventory fi
        JOIN business_units bu  ON bu.unit_id  = fi.unit_id
        JOIN fleet_lines     fl ON fl.line_id  = fi.line_id
        WHERE bu.unit_name = ? AND fl.line_name = ?;
        """,
        (unit_name, line_name),
    )
    return row[0] if row else None


def aggregate_vehicle_counts(line_name: str) -> int:
    """Return the *total* number of vehicles company-wide for the given line."""
    rows = _fetch_all(
        """
        SELECT SUM(fi.vehicle_count)
        FROM fleet_inventory fi
        JOIN fleet_lines fl ON fl.line_id = fi.line_id
        WHERE fl.line_name = ?;
        """,
        (line_name,),
    )
    total = rows[0][0] if rows and rows[0][0] is not None else 0
    return int(total)


def compute_ratio(numerator: int, denominator: int, round_to: int = 2) -> float:
    """Generic helper that returns ``round(numerator / denominator, round_to)``."""
    if denominator == 0:
        raise ValueError("Denominator may not be zero when computing a ratio.")
    return round(numerator / denominator, round_to)


# ---------------------------------------------------------------------------
# Distractor tools (NOT necessary for the asked question, add complexity)
# ---------------------------------------------------------------------------

def get_fuel_mix_for_unit(unit_name: str) -> Dict[str, float]:
    """Return the fuel usage mix (percentages) for a given business unit."""
    rows = _fetch_all(
        """
        SELECT fuel_type, percentage
        FROM fuel_type_stats fts
        JOIN business_units bu ON bu.unit_id = fts.unit_id
        WHERE bu.unit_name = ?;
        """,
        (unit_name,),
    )
    return {fuel: pct for fuel, pct in rows}


def get_average_downtime(line_name: str) -> Optional[float]:
    """Return average downtime (in days) for maintenance logs of a fleet line."""
    row = _fetch_one(
        """
        SELECT AVG(downtime_days)
        FROM maintenance_logs ml
        JOIN fleet_lines fl ON fl.line_id = ml.line_id
        WHERE fl.line_name = ?;
        """,
        (line_name,),
    )
    return round(row[0], 2) if row and row[0] is not None else None
