"""tools_augmented.py
A richer collection of callable utilities built on top of the *augmented* synthetic
finance database (created by `synthetic_db_generator_augmented.py`).

These helpers are purposely designed so that obtaining the Tier-1 capital ratio
for a given year is no longer a single function call.  Instead the agent has to:
  1. Resolve the human year (e.g. 2009) to its internal `year_id`.
  2. Resolve the human-readable ratio code (e.g. "tier_1_capital") to its
     internal `ratio_type_id`.
  3. Fetch the numeric value via the cross-table bridge.

Extra (distractor) helpers are also provided that *look* potentially useful but
are irrelevant to answering the stated question, thereby increasing the search
space for the agent.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union, Optional

# ---------------------------------------------------------------------------
# Internal DB connectivity helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path(__file__).parent / "synthetic_finance.db"


def _get_conn() -> sqlite3.Connection:
    """Return a connection to the local SQLite database (row factory → dict)."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# ---------------------------------------------------------------------------
# Core multi-hop tools (needed for the GOLD path) ---------------------------
# ---------------------------------------------------------------------------

def get_fiscal_year_id(year: int) -> int:
    """Return the surrogate primary-key ID for a given fiscal year.

    Raises
    ------
    ValueError
        If the year does not exist in the database.
    """
    query = "SELECT id FROM fiscal_years WHERE year = ? LIMIT 1"
    with _get_conn() as conn:
        row = conn.execute(query, (year,)).fetchone()
        if row is None:
            raise ValueError(f"No entry in fiscal_years for calendar year {year}.")
        return int(row["id"])


def get_ratio_type_id(ratio_code: str) -> int:
    """Return the surrogate ID for a ratio type code such as "tier_1_capital"."""
    query = "SELECT id FROM ratio_types WHERE code = ? LIMIT 1"
    with _get_conn() as conn:
        row = conn.execute(query, (ratio_code,)).fetchone()
        if row is None:
            raise ValueError(f"Unknown ratio type code '{ratio_code}'.")
        return int(row["id"])


def fetch_capital_ratio_by_ids(year_id: int, ratio_type_id: int) -> float:
    """Fetch the numeric value of a capital ratio knowing the foreign-key IDs.

    Parameters
    ----------
    year_id : int
        ID from `fiscal_years` (obtain via `get_fiscal_year_id`).
    ratio_type_id : int
        ID from `ratio_types` (obtain via `get_ratio_type_id`).
    """
    query = (
        "SELECT ratio_value FROM capital_ratio_measurements "
        "WHERE year_id = ? AND type_id = ? LIMIT 1"
    )
    with _get_conn() as conn:
        row = conn.execute(query, (year_id, ratio_type_id)).fetchone()
        if row is None:
            raise ValueError(
                "No capital ratio measurement found for year_id="
                f"{year_id} and type_id={ratio_type_id}."
            )
        return float(row["ratio_value"])

# ---------------------------------------------------------------------------
# Convenience math / formatting helpers (same behaviour as in tools.py) -----
# ---------------------------------------------------------------------------

def compute_difference(value_new: Union[int, float], value_old: Union[int, float]) -> float:
    """Return the arithmetic difference *rounded to 2 decimal places*."""
    return round(float(value_new) - float(value_old), 2)


def format_percentage(change_value: Union[int, float]) -> str:
    """Convert a float such as -0.25 into the stylised string "-.25%"."""
    change_value = float(change_value)
    if change_value < 0:
        formatted = f"-{str(abs(change_value)).lstrip('0')}%"
    else:
        formatted = f"{str(change_value).lstrip('0')}%"
    return formatted

# ---------------------------------------------------------------------------
# Distractor tools (not required for the task) ------------------------------
# ---------------------------------------------------------------------------

def get_macro_indicator(year: int, indicator_code: str) -> Optional[float]:
    """Return a macro-economic indicator value (e.g., GDP growth) for a year.

    Notes
    -----
    Totally irrelevant to the Tier-1 capital ratio question, but believable.
    """
    query = (
        "SELECT mi.value FROM macro_indicators mi "
        "JOIN fiscal_years fy ON fy.id = mi.year_id "
        "WHERE fy.year = ? AND mi.indicator = ? LIMIT 1"
    )
    with _get_conn() as conn:
        row = conn.execute(query, (year, indicator_code)).fetchone()
        return None if row is None else float(row["value"])


def list_available_macro_indicators() -> list[str]:
    """Return the set of distinct macro indicator codes present in the DB."""
    query = "SELECT DISTINCT indicator FROM macro_indicators ORDER BY indicator"
    with _get_conn() as conn:
        rows = conn.execute(query).fetchall()
        return [r["indicator"] for r in rows]
