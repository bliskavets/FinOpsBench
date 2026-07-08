"""
High-level helper functions ("tools") tailored for the *augmented* finance
DB produced by `synthetic_db_generator_augmented.py`.

The schema is intentionally fragmented so that no single table exposes the
final answer directly.  An agent must therefore chain several of the functions
below (multi-hop reasoning) to compute the quantity requested in the task.

Only a subset of these helpers is actually required to answer the question
("How many vehicles were operating on CNG in 2017?"), but a handful of extra
ones are provided as decoys so that the action space looks richer.
"""

from __future__ import annotations
import os
import sqlite3
from typing import List, Tuple, Union, Dict

# ---------------------------------------------------------------------------
# Internal utilities  (not exposed to the agent via __all__)
# ---------------------------------------------------------------------------
_DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")


def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()


def _fetchone(query: str, params: Tuple = ()) -> Tuple:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested entry not found in synthetic DB")
        return row
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool APIs
# ---------------------------------------------------------------------------

def list_business_units() -> List[str]:
    """Return a list of all business-unit names (e.g. "residential")."""
    rows = _fetchall("SELECT name FROM business_units ORDER BY name;")
    return [r[0] for r in rows]


def get_vehicle_count(year: int, business_unit: str) -> int:
    """Return the number of vehicles for *business_unit* in *year*."""
    row = _fetchone(
        """
        SELECT fi.vehicle_count
          FROM fleet_inventory fi
          JOIN business_units bu ON bu.id = fi.business_id
         WHERE fi.year = ? AND bu.name = ?;
        """,
        (year, business_unit),
    )
    return int(row[0])


def get_fuel_share_percent(year: int, fuel_type: str) -> float:
    """Return the fleet share (in percent) of *fuel_type* in *year*."""
    row = _fetchone(
        "SELECT share_percent FROM fleet_fuel_mix WHERE year = ? AND fuel_type = ?;",
        (year, fuel_type),
    )
    return float(row[0])


def aggregate_vehicle_counts(year: int, business_units: List[str] | None = None) -> int:
    """Return the total fleet size for *year* by summing individual business units.

    If *business_units* is provided the aggregation is limited to that subset.
    Otherwise all business units are included.
    """
    if not business_units:
        business_units = list_business_units()
    # Prepare dynamic placeholders for SQL IN clause
    placeholders = ",".join(["?"] * len(business_units))
    params: List[Union[int, str]] = [year] + business_units
    query = (
        """
        SELECT SUM(fi.vehicle_count) AS total
          FROM fleet_inventory fi
          JOIN business_units bu ON bu.id = fi.business_id
         WHERE fi.year = ? AND bu.name IN ("""
        + placeholders
        + ");"
    )
    return int(_fetchone(query, tuple(params))[0])


def calculate_absolute_number_from_percentage(percentage: float, absolute_total: int) -> int:
    """Helper to translate a percentage into an absolute number (rounded)."""
    return int(round(absolute_total * (percentage / 100.0)))

# ---------------------------------------------------------------------------
# Distraction / decoy helpers (not needed for the correct path)
# ---------------------------------------------------------------------------

def get_misc_metric(year: int, metric_name: str) -> float:
    """Retrieve an arbitrary metric value from the misc_metrics table.

    This helper is *not* necessary to answer the core question but exists to
    enlarge the tool space and potentially mislead unsophisticated agents.
    """
    try:
        row = _fetchone(
            "SELECT value FROM misc_metrics WHERE year = ? AND metric = ?;", (year, metric_name)
        )
        return float(row[0])
    except ValueError:
        raise ValueError("No such metric for the given year in misc_metrics table.")


def get_average_age(year: int, business_unit: str) -> float:
    """Return average vehicle age (years) for a particular business unit in a year.

    Another decoy – not required for solving the task.
    """
    row = _fetchone(
        """
        SELECT fi.avg_age_years
          FROM fleet_inventory fi
          JOIN business_units bu ON bu.id = fi.business_id
         WHERE fi.year = ? AND bu.name = ?;
        """,
        (year, business_unit),
    )
    return float(row[0])


# Registry of call-ables to make reflection simpler in generic agent harnesses
__all__ = [
    "list_business_units",
    "get_vehicle_count",
    "aggregate_vehicle_counts",
    "get_fuel_share_percent",
    "calculate_absolute_number_from_percentage",
    "get_misc_metric",  # decoy
    "get_average_age",  # decoy
]
