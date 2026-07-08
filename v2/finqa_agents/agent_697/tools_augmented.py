"""tools_augmented.py

A richer set of abstractions on top of the *augmented* synthetic database.  
The goal of this module is to give an agent multiple (and sometimes
orthogonal) ways of retrieving information so that solving the task
requires reasoning over several hops.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")  # single location for the SQLite file

# ---------------------------------------------------------------------------
# Internal helpers – NOT exposed to the outside world
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple) -> List[Tuple]:
    """Execute *query* against the DB and return all rows.

    This helper purposefully hides SQL details from the tools’ public surface
    so that an agent cannot perform arbitrary SQL injection.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_single_value(query: str, params: Tuple) -> Optional[float]:
    """Run *query* and return the first column of the first row, if any."""
    rows = _run_query(query, params)
    if not rows:
        return None
    return rows[0][0]

# ---------------------------------------------------------------------------
# Public-facing TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

# --- Metadata helpers -------------------------------------------------------

def list_available_years() -> List[int]:
    """Return **all** calendar years for which *any* information exists.

    The years are sorted in ascending order.
    """
    rows = _run_query("SELECT id FROM years ORDER BY id ASC;", tuple())
    return [row[0] for row in rows]


def get_year_id(note_contains: str) -> Optional[int]:
    """Find a *year_id* whose textual *note* contains the given substring.

    Example
    -------
    >>> get_year_id("2015")
    2015

    Returns *None* if no match is found.
    """
    query = "SELECT id FROM years WHERE note LIKE ? LIMIT 1;"
    return _fetch_single_value(query, (f"%{note_contains}%",))

# --- Core financial information --------------------------------------------

def get_average_spot_rate_by_year_id(year_id: int) -> Optional[float]:
    """Return the *average spot rate* (R$/MWh) for the specified *year_id*.

    If the information is missing in the database, the function returns
    ``None``.
    """
    query = "SELECT average_rate FROM average_spot_rates WHERE year_id = ?;"
    return _fetch_single_value(query, (year_id,))


def calculate_percentage_change(start_value: float, end_value: float) -> str:
    """Return the rounded percentage change from *start_value* → *end_value*.

    The result is expressed as a string with the percent sign, e.g. "-67%".
    """
    if start_value is None or end_value is None:
        raise ValueError("Both start_value and end_value must be present.")

    change = (end_value - start_value) / start_value * 100
    rounded = int(round(change))
    return f"{rounded}%"

# --- Distraction / supplementary information -------------------------------

def get_hydrology_index(year: int, subsystem: str) -> Optional[float]:
    """Return a fictitious hydrology index for the given *year* & *subsystem*.

    The value has **no** bearing on the question being asked but may appear
    superficially relevant to the Brazilian electricity market.
    """
    query = (
        "SELECT hydro_index FROM hydrology_conditions "
        "WHERE year_id = ? AND subsystem = ? LIMIT 1;"
    )
    return _fetch_single_value(query, (year, subsystem))
