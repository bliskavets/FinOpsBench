"""tools_augmented.py

High-level abstractions over the augmented synthetic finance database.  Each
function in this module is a *tool* that can be invoked by an LLM agent.  No
SQL knowledge is required from the agent – all database interactions are
wrapped in user-friendly Python callables with descriptive names.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)                                    #
# ---------------------------------------------------------------------------

DB_PATH: str = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the database."""

    path = db_path or DB_PATH
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# TOOLS                                                                      #
# ---------------------------------------------------------------------------

# 1. Discovery helpers -------------------------------------------------------

def list_measurement_types() -> List[str]:
    """Return all available measurement type names in alphabetical order."""

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM measurement_type ORDER BY name ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_measurement_type_id(measurement_name: str) -> int:
    """Get the internal identifier for a measurement type.

    Parameters
    ----------
    measurement_name : str
        Human-readable measurement name, e.g. ``"DVA_SENSITIVITY_1BP"``.
    """

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT measurement_type_id FROM measurement_type WHERE name = ?;",
            (measurement_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Unknown measurement type: {measurement_name}")
    return int(row[0])


# 2. Calendar utilities ------------------------------------------------------

def list_years_for_measurement(measurement_name: str) -> List[int]:
    """Return a list of calendar years for which data exists for *measurement_name*."""

    mt_id = get_measurement_type_id(measurement_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT d.year
            FROM dim_date d
            JOIN dva_measurement_fact f ON f.date_id = d.date_id
            WHERE f.measurement_type_id = ?
            ORDER BY d.year ASC;
            """,
            (mt_id,),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_latest_two_years(measurement_name: str) -> Tuple[int, int]:
    """Return the two most recent consecutive years with data for *measurement_name*."""

    years = list_years_for_measurement(measurement_name)
    if len(years) < 2:
        raise ValueError(
            f"Need at least two data points to compute year-over-year change for {measurement_name}."
        )
    return years[-2], years[-1]


# 3. Data retrieval ----------------------------------------------------------

def get_measurement_value(measurement_name: str, year: int) -> float:
    """Fetch the numeric value (in millions) for *measurement_name* on 31-Dec-*year*."""

    mt_id = get_measurement_type_id(measurement_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT f.value_millions
            FROM dva_measurement_fact f
            JOIN dim_date d ON d.date_id = f.date_id
            WHERE f.measurement_type_id = ? AND d.year = ?
            """,
            (mt_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value found for measurement '{measurement_name}' in year {year}."
            )
    return float(row[0])


# 4. Computation helpers -----------------------------------------------------

def compute_percentage_change(old_value: float, new_value: float, precision: int = 2) -> str:
    """Return the percentage change from *old_value* to *new_value* as a string.

    Example
    -------
    >>> compute_percentage_change(35.0, 34.0)
    '-2.86%'
    """

    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change.")
    pct = ((new_value - old_value) / old_value) * 100
    return f"{pct:.{precision}f}%"


# 5. High-level shortcut (not strictly necessary) ---------------------------

def get_year_over_year_change(measurement_name: str) -> str:
    """Compute the YoY percentage change for the *latest* two years of *measurement_name*."""

    prev_year, curr_year = get_latest_two_years(measurement_name)
    prev_val = get_measurement_value(measurement_name, prev_year)
    curr_val = get_measurement_value(measurement_name, curr_year)
    return compute_percentage_change(prev_val, curr_val)


# 6. Distractor tools --------------------------------------------------------

def get_average_measurement(measurement_name: str) -> float:
    """Return the arithmetic mean of all historical values for *measurement_name* (in millions)."""

    mt_id = get_measurement_type_id(measurement_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(value_millions)
            FROM dva_measurement_fact
            WHERE measurement_type_id = ?
            """,
            (mt_id,),
        )
        (avg_val,) = cur.fetchone()
    return float(avg_val)


def get_var_99_for_year(year: int) -> float:
    """Return a completely unrelated risk metric (1-day 99% VaR) to mislead inattentive agents."""

    # measurement_type 3 is VAR_99_CONF_LEVEL in the augmented DB generator
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT f.value_millions
            FROM dva_measurement_fact f
            JOIN dim_date d ON d.date_id = f.date_id
            WHERE f.measurement_type_id = 3 AND d.year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No VaR data for year {year}.")
    return float(row[0])