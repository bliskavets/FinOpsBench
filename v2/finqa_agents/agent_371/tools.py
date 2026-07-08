"""tools.py
---------
A small collection of high-level helper utilities that expose **only** the
semantically-relevant information an agent needs in order to reason about the
company’s fleet composition.  All SQL access is hidden behind these helper
functions – the agent only sees simple, human-readable tools.

The database **synthetic_finance.db** must already exist (it is created by
``synthetic_db_generator.py``).  Every function establishes a short-lived
connection, queries the database and then closes the connection.  This makes
the helpers stateless and safe to call multiple times in any order.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, Any

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = os.getenv("FLEET_DB_PATH", "synthetic_finance.db")


def _run_query(query: str, params: tuple | None = None) -> list[tuple[Any, ...]]:
    """Run a read-only SQL query and return all fetched rows."""
    params = params or ()
    with sqlite3.connect(_DEFAULT_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools – these are what the agent will be able to call.
# ---------------------------------------------------------------------------

def get_vehicle_count_by_line(line_of_business: str) -> int:
    """Return the number of vehicles that belong to the given line of business.

    Valid *line_of_business* values include "residential", "commercial",
    "industrial", etc.  The function raises *ValueError* if the requested line
    cannot be found in the database.
    """
    rows = _run_query(
        "SELECT num_vehicles FROM fleet_vehicle_info WHERE line_of_business = ?",
        (line_of_business.lower(),),
    )
    if not rows:
        raise ValueError(
            f"No entry for line_of_business = '{line_of_business}' in the fleet table."
        )
    # First (and only) column of the first row holds the count.
    return int(rows[0][0])


def get_total_fleet_size() -> int:
    """Return the total number of vehicles in the company’s fleet.

    The function first tries to read the pre-computed "total" row (if present);
    if that row does not exist, it falls back to summing all individual lines
    of business.  This abstraction shields the agent from the underlying data
    layout.
    """
    # Try the dedicated total row – fastest path if available.
    rows = _run_query(
        "SELECT num_vehicles FROM fleet_vehicle_info WHERE line_of_business = 'total'"
    )
    if rows:
        return int(rows[0][0])

    # Fallback: sum every individual line.
    rows = _run_query("SELECT SUM(num_vehicles) FROM fleet_vehicle_info")
    return int(rows[0][0] if rows and rows[0][0] is not None else 0)


# Optional / extra – not needed for the correct solution but may distract an
# over-eager agent.  Exposing additional, irrelevant information makes the
# environment slightly harder.

def get_average_vehicle_age_by_line(line_of_business: str) -> float:
    """Return the average age (in years) of vehicles for the given business line."""
    rows = _run_query(
        "SELECT average_age_years FROM fleet_vehicle_info WHERE line_of_business = ?",
        (line_of_business.lower(),),
    )
    if not rows:
        raise ValueError(
            f"No entry for line_of_business = '{line_of_business}' in the fleet table."
        )
    return float(rows[0][0])


# A registry of the public tools.  The test harness / agent loader can import
# this list to automatically expose all functions whose names start with
# "get_".
__all__ = [
    "get_vehicle_count_by_line",
    "get_total_fleet_size",
    "get_average_vehicle_age_by_line",
]
