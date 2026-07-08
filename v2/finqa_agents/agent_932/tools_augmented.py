"""
Extended set of tools for the augmented finance environment.

Every tool here is a thin, human-readable abstraction on top of the
`synthetic_finance.db` SQLite database produced by
`synthetic_db_generator_augmented.py`.

The tools are written so that an agent must typically perform several
independent calls (multi-hop) to reach the final answer required by the
scenario – the percentage change in carrying values for the company’s
long-term debt (excluding current portion) between 2011 and 2012.

Several extra / distracting utilities are also exposed.  They return
perfectly valid information but are **not** necessary for answering the
question, increasing the likelihood of an incorrect reasoning chain if the
agent fails to plan carefully.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # default location created by the generator

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT and return all rows."""
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        con.close()


def _fetchone(query: str, params: tuple = ()) -> Tuple | None:
    """Run a SELECT and return the first row (or None)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# Tools that are POTENTIALLY useful to solve the task
# ---------------------------------------------------------------------------

def search_instruments(keyword: str) -> List[str]:
    """
    Return a list of instrument names that contain the supplied keyword
    (case-insensitive).  Helpful for discovering the exact canonical name
    of a financial instrument prior to requesting its id.
    """
    pattern = f"%{keyword.lower()}%"
    rows = _fetchall(
        "SELECT name FROM instruments WHERE LOWER(name) LIKE ? ORDER BY name;",
        (pattern,),
    )
    return [r[0] for r in rows]


def get_instrument_id(name: str) -> int:
    """
    Given the *exact* name of an instrument, return its internal numeric id.
    Raises a ValueError if the instrument does not exist.
    """
    row = _fetchone(
        "SELECT id FROM instruments WHERE name = ?;",
        (name,),
    )
    if row is None:
        raise ValueError(f"Instrument '{name}' not found in database.")
    return int(row[0])


def get_carrying_value(instrument_id: int, year: int) -> float:
    """
    Fetch the carrying value (in millions USD) for the specified instrument
    and fiscal year.
    """
    row = _fetchone(
        """
        SELECT amount FROM valuations
        WHERE instrument_id = ? AND year = ? AND value_type = 'carrying';
        """,
        (instrument_id, year),
    )
    if row is None:
        raise ValueError(
            f"No carrying value found for instrument_id={instrument_id}, year={year}"
        )
    return float(row[0])


def compute_percentage_difference(new_value: float, reference_value: float) -> float:
    """
    Compute the percentage change from `reference_value` to `new_value`.

    Formula used:
        ((new_value - reference_value) / reference_value) * 100
    """
    if reference_value == 0:
        raise ZeroDivisionError("Reference value is zero; cannot compute percentage.")
    return ((new_value - reference_value) / reference_value) * 100

# ---------------------------------------------------------------------------
# Distraction / supplementary tools (NOT needed for the final answer)
# ---------------------------------------------------------------------------

def get_fair_value(instrument_id: int, year: int) -> float:
    """Return the *fair* value for an instrument in a given year."""
    row = _fetchone(
        """
        SELECT amount FROM valuations
        WHERE instrument_id = ? AND year = ? AND value_type = 'fair';
        """,
        (instrument_id, year),
    )
    if row is None:
        raise ValueError(
            f"No fair value found for instrument_id={instrument_id}, year={year}"
        )
    return float(row[0])


def list_hedge_types(instrument_id: int) -> List[str]:
    """Return distinct hedge types linked to a particular instrument."""
    rows = _fetchall(
        "SELECT DISTINCT hedge_type FROM hedges WHERE instrument_id = ?;",
        (instrument_id,),
    )
    return [r[0] for r in rows]


def get_average_interest_rate(start_year: int, end_year: int) -> Union[float, None]:
    """
    Compute the average of the stored synthetic interest rates for the
    inclusive range [`start_year`, `end_year`].  Purely informational.
    """
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year")
    rows = _fetchall(
        "SELECT rate FROM interest_rates WHERE year BETWEEN ? AND ?;",
        (start_year, end_year),
    )
    if not rows:
        return None
    rates = [r[0] for r in rows]
    return sum(rates) / len(rates)

# ---------------------------------------------------------------------------
# Re-export for star import hygiene
# ---------------------------------------------------------------------------
__all__ = [
    "search_instruments",
    "get_instrument_id",
    "get_carrying_value",
    "compute_percentage_difference",
    "get_fair_value",
    "list_hedge_types",
    "get_average_interest_rate",
]