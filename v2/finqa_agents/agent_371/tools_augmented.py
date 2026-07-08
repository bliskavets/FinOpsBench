"""tools_augmented.py
=====================================
High-level helper utilities that expose **only** semantically meaningful
operations over the *augmented* fleet database produced by
``synthetic_db_generator_augmented.py``.  The database schema is highly
normalized and contains many decoy rows / tables.  These helpers hide all
SQL complexity from the agent while still forcing it to chain together a
few calls to arrive at the correct solution.

A quick reminder of the relevant schema pieces:
    business_lines(id, name, high_level_segment)
    fleet_counts(business_line_id, reporting_date, vehicle_count)
    fleet_average_age(business_line_id, reporting_date, avg_age_years)  # noise
    maintenance_programs(...)                                            # noise

Only *fleet_counts* for reporting_date = "2014-12-31" hold the values
required to answer the question, yet the helper set purposefully offers
alternative – and possibly misleading – entry points (e.g. the "latest"
counts, average ages, etc.).
"""
from __future__ import annotations

import os
import sqlite3
from typing import Any, List

_DEFAULT_DB_PATH = os.getenv("FLEET_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal convenience helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _run_query(sql: str, params: tuple | None = None) -> list[tuple[Any, ...]]:
    params = params or ()
    with sqlite3.connect(_DEFAULT_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tool functions – these will be registered with the agent.
# ---------------------------------------------------------------------------

def list_all_reporting_dates() -> List[str]:
    """Return every distinct reporting date available in the *fleet_counts* table."""
    rows = _run_query("SELECT DISTINCT reporting_date FROM fleet_counts ORDER BY reporting_date")
    return [r[0] for r in rows]


def get_latest_reporting_date() -> str:
    """Return the most recent reporting date present in the database.

    WARNING: This is *not* the date referenced by the disclosure excerpt
    (which is 2014-12-31) and therefore represents a potential distraction.
    """
    rows = _run_query("SELECT MAX(reporting_date) FROM fleet_counts")
    return rows[0][0]


def get_business_lines() -> List[str]:
    """Return a list of all business-line names (e.g. "residential")."""
    rows = _run_query("SELECT name FROM business_lines ORDER BY name")
    return [r[0] for r in rows]


def get_vehicle_count(line_of_business: str, reporting_date: str) -> int:
    """Return the vehicle count for the given *line_of_business* on *reporting_date*.

    Example::
        get_vehicle_count("residential", "2014-12-31")  ➔  7600
    """
    rows = _run_query(
        """
        SELECT fc.vehicle_count
        FROM fleet_counts AS fc
        JOIN business_lines AS bl ON bl.id = fc.business_line_id
        WHERE bl.name = ? AND fc.reporting_date = ?
        """,
        (line_of_business.lower(), reporting_date),
    )
    if not rows:
        raise ValueError(
            f"No fleet count for business line '{line_of_business}' on date '{reporting_date}'."
        )
    return int(rows[0][0])


def get_total_fleet_size(reporting_date: str) -> int:
    """Return the *total* fleet size (sum across all business lines) on *reporting_date*."""
    rows = _run_query(
        """
        SELECT SUM(fc.vehicle_count)
        FROM fleet_counts AS fc
        WHERE fc.reporting_date = ?
        """,
        (reporting_date,),
    )
    total = rows[0][0]
    if total is None:
        raise ValueError(f"No fleet data found for reporting_date = '{reporting_date}'.")
    return int(total)

# ---------------------------------------------------------------------------
# Additional, non-essential helpers (potential distractions)
# ---------------------------------------------------------------------------

def get_average_age(line_of_business: str, reporting_date: str) -> float:
    """Return the average vehicle age for the given line/date (not needed for the task)."""
    rows = _run_query(
        """
        SELECT fa.avg_age_years
        FROM fleet_average_age AS fa
        JOIN business_lines AS bl ON bl.id = fa.business_line_id
        WHERE bl.name = ? AND fa.reporting_date = ?
        """,
        (line_of_business.lower(), reporting_date),
    )
    if not rows:
        raise ValueError(
            f"No average-age record for business line '{line_of_business}' on '{reporting_date}'."
        )
    return float(rows[0][0])


# Exported names for automatic tool registration.
__all__ = [
    "list_all_reporting_dates",
    "get_latest_reporting_date",
    "get_business_lines",
    "get_vehicle_count",
    "get_total_fleet_size",
    "get_average_age",
]
