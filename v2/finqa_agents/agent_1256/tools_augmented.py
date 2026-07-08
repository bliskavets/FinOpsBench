"""tools_augmented.py – Extended toolset for the augmented synthetic DB (step 6)
-----------------------------------------------------------------------------
This module exposes a richer collection of *tools* that an autonomous agent
can invoke to solve the Basel-I percentage question.  All low-level SQL
interactions are hidden behind human-readable helper functions.  Only a subset
of the tools is actually needed for the correct solution; the rest act as
plausible distractors.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"  # default file name used by the generators

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be exposed to the agent directly)
# ---------------------------------------------------------------------------

def _connect() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection (foreign keys already enabled)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # named access (optional convenience)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _query_single(conn: sqlite3.Connection, query: str, params: Tuple) -> Optional[float]:
    cur = conn.execute(query, params)
    row = cur.fetchone()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Public tools – these will be registered with the agent
# ---------------------------------------------------------------------------

# 1) Entity discovery  -------------------------------------------------------

def get_entity_id_by_name(entity_name: str) -> int:
    """Return the *entity_id* that matches the provided entity *name*.

    Example
    -------
    >>> get_entity_id_by_name("JPMorgan Chase & Co.")
    1
    """
    with _connect() as conn:
        cur = conn.execute(
            "SELECT entity_id FROM entities WHERE name = ? LIMIT 1;",
            (entity_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Entity with name '{entity_name}' not found in DB.")
        return int(row[0])


# 2) Capital metrics retrieval  --------------------------------------------

def get_capital_metric(entity_id: int, year: int, metric_code: str) -> float:
    """Generic accessor for *capital_metrics* value (single number)."""
    with _connect() as conn:
        value = _query_single(
            conn,
            """
            SELECT value
            FROM capital_metrics
            WHERE entity_id = ? AND year = ? AND metric_code = ?
            LIMIT 1;
            """,
            (entity_id, year, metric_code),
        )
        if value is None:
            raise ValueError(
                f"Metric '{metric_code}' for entity {entity_id} / {year} not found."
            )
        return value


def get_tier1_common_basel_i(entity_name: str, year: int) -> float:
    """Convenience wrapper to fetch Tier-1 Common capital under Basel I rules."""
    entity_id = get_entity_id_by_name(entity_name)
    return get_capital_metric(entity_id, year, "tier1_common_basel_i")


# 3) Adjustment details retrieval  -----------------------------------------

def get_adjustment_value(
    entity_id: int,
    year: int,
    adjustment_type: str,
    component: str,
) -> float:
    """Generic accessor for *adjustment_details*."""
    with _connect() as conn:
        value = _query_single(
            conn,
            """
            SELECT value
            FROM adjustment_details
            WHERE entity_id = ? AND year = ?
                  AND adjustment_type = ? AND component = ?
            LIMIT 1;
            """,
            (entity_id, year, adjustment_type, component),
        )
        if value is None:
            raise ValueError(
                f"Adjustment ({adjustment_type}/{component}) for entity {entity_id} / {year} not found."
            )
        return value


def get_aoci_adjustments_afs_pension_opeb(entity_name: str, year: int) -> float:
    """Return the specific AOCI adjustment for AFS securities & Pension/OPEB."""
    entity_id = get_entity_id_by_name(entity_name)
    return get_adjustment_value(entity_id, year, "AOCI", "AFS_Pension_OPEB")


# 4) Utility – percentage computation  --------------------------------------

def compute_percentage(part: float, whole: float, decimals: int = 1) -> str:
    """Return `part / whole` formatted as a percentage string (e.g., "2.9%")."""
    if whole == 0:
        raise ZeroDivisionError("`whole` cannot be zero when computing a percentage.")
    pct = round(part / whole * 100, decimals)
    return f"{pct}%"


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (not required by the correct plan)
# ---------------------------------------------------------------------------


def list_metric_codes(entity_name: str, year: int) -> List[str]:
    """Return all metric codes available for the given entity & year."""
    entity_id = get_entity_id_by_name(entity_name)
    with _connect() as conn:
        cur = conn.execute(
            "SELECT DISTINCT metric_code FROM capital_metrics WHERE entity_id = ? AND year = ?;",
            (entity_id, year),
        )
        return [row[0] for row in cur.fetchall()]


def get_all_adjustments(entity_name: str, year: int, adjustment_type: str) -> List[Tuple[str, float]]:
    """Return `(component, value)` pairs for all adjustments of *adjustment_type* for the entity/year."""
    entity_id = get_entity_id_by_name(entity_name)
    with _connect() as conn:
        cur = conn.execute(
            """
            SELECT component, value
            FROM adjustment_details
            WHERE entity_id = ? AND year = ? AND adjustment_type = ?;
            """,
            (entity_id, year, adjustment_type),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
