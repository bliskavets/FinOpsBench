"""Augmented set of tools for the synthetic finance environment.

These tools sit on top of the *augmented* SQLite database created by
`synthetic_db_generator_augmented.py`.  The schema is more elaborate than in
the minimal version, so the agent must chain several calls to obtain the final
answer.

Main design goals:
1.  Force multi-hop reasoning (at least three distinct tool calls are
    necessary to retrieve a single year’s reserve figure in billions):
       calendar_year ─→ year_id ─→ amount_million ─→ amount_billion
2.  Provide additional, irrelevant tools that could distract an uninformed
    agent.
3.  Preserve full reachability of the correct answer.

Available tables (recap):
    dim_year            (year_id, calendar_year, description)
    dim_reserve_type    (reserve_type_id, category, description)
    fact_reserves       (year_id, reserve_type_id, amount_million)
    dim_unit_conversion (unit, factor_to_billion)

All database interaction stays behind a thin abstraction so the agent never
writes raw SQL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

###############################################################################
# Internal helpers (NOT exposed as public tools)
###############################################################################

_DB_PATH = Path("synthetic_finance.db")


def _fetch_one(sql: str, params: Tuple) -> Tuple:
    """Run *sql* with *params* and return the first row as a tuple.
    Raise ValueError if no row is returned.
    """
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for query.")
        return row
    finally:
        conn.close()


def _fetch_all(sql: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(sql, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

###############################################################################
# Public tools – exposed to the agent
###############################################################################

# 1. YEAR RELATED ****************************************************************

def get_year_id(calendar_year: int) -> int:
    """Return the *year_id* used internally by the database for the given
    four-digit *calendar_year* (e.g., 2014 → 3).
    """
    (year_id,) = _fetch_one(
        "SELECT year_id FROM dim_year WHERE calendar_year = ?", (calendar_year,)
    )
    return int(year_id)


def list_all_years() -> List[int]:
    """Return a list of all calendar years present in the database (noise tool)."""
    rows = _fetch_all("SELECT calendar_year FROM dim_year ORDER BY calendar_year")
    return [int(r[0]) for r in rows]

# 2. RESERVE TYPE RELATED ********************************************************

def get_reserve_type_id(category: str) -> int:
    """Return the *reserve_type_id* for the given reserve *category*.
    Categories include "specific", "general", "economic" etc.
    """
    (rt_id,) = _fetch_one(
        "SELECT reserve_type_id FROM dim_reserve_type WHERE category = ?",
        (category.lower(),),
    )
    return int(rt_id)


def list_reserve_categories() -> List[str]:
    """Return all available reserve categories (noise tool)."""
    rows = _fetch_all("SELECT category FROM dim_reserve_type ORDER BY category")
    return [r[0] for r in rows]

# 3. FACT QUERIES *****************************************************************

def get_reserve_amount_million(year_id: int, reserve_type_id: int) -> float:
    """Return the reserve amount *in millions* of USD for the given
    *(year_id, reserve_type_id)* pair.
    """
    (amt,) = _fetch_one(
        """
        SELECT amount_million
          FROM fact_reserves
         WHERE year_id = ?
           AND reserve_type_id = ?
        """,
        (year_id, reserve_type_id),
    )
    return float(amt)


# 4. UNIT CONVERSION **************************************************************

def convert_unit(amount: Union[int, float], from_unit: str, to_unit: str) -> float:
    """Convert *amount* from *from_unit* to *to_unit* based on factors stored in
    dim_unit_conversion. Example: convert_unit(400, "million", "billion") -> 0.4
    """
    (from_factor,) = _fetch_one(
        "SELECT factor_to_billion FROM dim_unit_conversion WHERE unit = ?",
        (from_unit.lower(),),
    )
    (to_factor,) = _fetch_one(
        "SELECT factor_to_billion FROM dim_unit_conversion WHERE unit = ?",
        (to_unit.lower(),),
    )
    # amount_in_billion = amount * from_factor; then convert to desired unit
    amount_in_billion = float(amount) * float(from_factor)
    return amount_in_billion / float(to_factor)


# Convenience wrapper for the most common conversion in our task -------------

def million_to_billion(amount_million: Union[int, float]) -> float:
    """Convert a numeric amount expressed in millions of USD to billions."""
    return convert_unit(amount_million, "million", "billion")

# 5. GENERIC MATH & FORMATTING ***************************************************

def add_numbers(a: Union[int, float], b: Union[int, float]) -> float:
    """Return a + b as float."""
    return float(a) + float(b)


def format_billion_number(number: Union[int, float]) -> str:
    """Format numbers expressed in *billions* to match the punctuation style of
    the original document.  Leading zero is omitted when the absolute value is
    < 1. Examples: 0.9 → ".9", 1.2 → "1.2".
    """
    num = float(number)
    text = ("%g" % num).rstrip("0").rstrip(".")
    if abs(num) < 1 and text.startswith("0"):
        text = text[1:]
    return text

# 6. DISTRACTOR / NOISE TOOLS ****************************************************

def get_general_reserve_amount_billion(calendar_year: int) -> float:
    """Return *general* reserve amount for *calendar_year* directly in billions.
    Serves as a potential distraction; not needed for the target question."""
    y_id = get_year_id(calendar_year)
    rt_id = get_reserve_type_id("general")
    amount_mil = get_reserve_amount_million(y_id, rt_id)
    return million_to_billion(amount_mil)


def list_unit_conversion_factors() -> List[Tuple[str, float]]:
    """Return full contents of dim_unit_conversion (another distraction)."""
    return _fetch_all("SELECT unit, factor_to_billion FROM dim_unit_conversion")
