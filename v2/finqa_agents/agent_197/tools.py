"""tools.py

Human-readable helper functions ("tools") that an autonomous agent can call
in order to reason about Entergy’s nuclear power-plant data without touching
SQL directly.  Each tool wraps exactly one short database query or a small
piece of pure Python logic.  By composing them the agent can obtain the
length of a plant’s lease in several reasoning hops.

Only the tools strictly necessary to solve the current task are exposed.
More will be added in the augmented version of the environment.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (internal use only, not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[str]:
    """Utility that runs *query* expecting a single scalar result."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_plant_acquisition_date(plant_name: str) -> str:
    """Return the acquisition date (ISO YYYY-MM-DD string) for *plant_name*."""
    result = _fetch_single_value(
        """
        SELECT acquired_date
        FROM nuclear_plants
        WHERE LOWER(plant_name) = LOWER(?)
        """,
        (plant_name,),
    )
    if result is None:
        raise ValueError(f"No acquisition date found for plant '{plant_name}'.")
    return result


def get_plant_license_expiry_date(plant_name: str) -> str:
    """Return the license expiration date (ISO YYYY-MM-DD string) for *plant_name*."""
    result = _fetch_single_value(
        """
        SELECT license_expiry_date
        FROM nuclear_plants
        WHERE LOWER(plant_name) = LOWER(?)
        """,
        (plant_name,),
    )
    if result is None:
        raise ValueError(f"No license expiry date found for plant '{plant_name}'.")
    return result


def extract_year(date_string: str) -> int:
    """Given an ISO date string (YYYY-MM-DD) return the calendar year as int."""
    try:
        year = int(date_string.split("-")[0])
    except Exception as exc:
        raise ValueError(f"Cannot extract year from '{date_string}'.") from exc
    return year


def years_between(start_year: int, end_year: int) -> int:
    """Return *end_year* − *start_year* (positive integer)."""
    if end_year < start_year:
        raise ValueError("end_year must not be earlier than start_year")
    return end_year - start_year

# A list that an orchestration framework can introspect to discover tools.
__all__ = [
    "get_plant_acquisition_date",
    "get_plant_license_expiry_date",
    "extract_year",
    "years_between",
]