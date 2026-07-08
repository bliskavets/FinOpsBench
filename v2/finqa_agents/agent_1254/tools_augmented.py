import sqlite3
import math
from pathlib import Path
from typing import List, Union

"""
Tools – Augmented Layer
-----------------------
This module exposes a *richer* (and purposely more granular) set of helper
functions on top of the **augmented** synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The overall idea is to force an agent to take **multiple hops** before it can
retrieve the target numbers it needs.  In particular, an agent must typically:

    1. Translate a human fiscal year (e.g. 2012) to an *internal* `year_id`.
    2. Resolve an assumption name (e.g. "expected_volatility") to an
       `assumption_id`.
    3. Look-up the numeric value via the combination of `(year_id,
       assumption_id)`.
    4. Perform any required post-processing (e.g. computing percentage change
       or formatting).

Several *distractor* tools are also provided.  They mirror real-world data
needs (macro-economic indicators, employee stats, …) yet are irrelevant to the
question at hand.  A short-sighted agent may call them and go down the wrong
rabbit hole.

NOTE: Direct SQL access is *intentionally* not exposed.
"""

###############################################################################
# Constants & Internal Helpers                                                #
###############################################################################

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")


def _connect() -> sqlite3.Connection:
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database 'synthetic_finance.db' not found next to tools_augmented.py. "
            "Run synthetic_db_generator_augmented.py first."
        )
    return sqlite3.connect(str(_DB_PATH))


def _fetch_one(query: str, params: tuple) -> Union[int, float, None]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    conn = _connect()
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Core – *Useful* tools                                                       #
###############################################################################

def list_fiscal_years() -> List[int]:
    """Return all fiscal years available in the database (sorted)."""
    rows = _fetch_all("SELECT fiscal_year FROM fiscal_years ORDER BY fiscal_year")
    return [r[0] for r in rows]


def get_fiscal_year_id(fiscal_year: int) -> int:
    """Return the *internal* primary-key ID for a given fiscal year (e.g. 2012 → 3)."""
    year_id = _fetch_one(
        "SELECT id FROM fiscal_years WHERE fiscal_year = ?", (fiscal_year,)
    )
    if year_id is None:
        raise ValueError(f"Fiscal year {fiscal_year} is not present in the DB.")
    return int(year_id)


def list_assumptions_in_category(category_name: str) -> List[str]:
    """Return assumption names that belong to the specified category."""
    rows = _fetch_all(
        """
        SELECT a.assumption_name
          FROM assumptions AS a
          JOIN assumption_categories AS c ON c.id = a.category_id
         WHERE c.category_name = ?
         ORDER BY a.assumption_name
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_assumption_id(assumption_name: str) -> int:
    """Translate an assumption name (text) into its internal ID."""
    aid = _fetch_one(
        "SELECT id FROM assumptions WHERE assumption_name = ?", (assumption_name,)
    )
    if aid is None:
        raise ValueError(f"Unknown assumption name: {assumption_name}")
    return int(aid)


def get_assumption_value(year_id: int, assumption_id: int) -> float:
    """Return the numeric value for a (year_id, assumption_id) pair."""
    val = _fetch_one(
        """
        SELECT value
          FROM assumption_values
         WHERE year_id = ? AND assumption_id = ?
        """,
        (year_id, assumption_id),
    )
    if val is None:
        raise ValueError(
            f"No value recorded for year_id={year_id}, assumption_id={assumption_id}."
        )
    return float(val)


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Utility to compute the % change from *old* → *new* (returns raw float)."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return ((new_value - old_value) / old_value) * 100.0


def floor_to_two_decimals(value: float) -> float:
    """Return the value truncated (floored) to two decimal places."""
    return math.floor(value * 100) / 100.0

###############################################################################
# Distractor / Irrelevant tools                                               #
###############################################################################

def get_macro_indicator(year: int, indicator_name: str) -> float:
    """Fetch a macro-economic indicator (irrelevant to the stock-option question)."""
    val = _fetch_one(
        "SELECT value FROM macro_indicators WHERE year = ? AND indicator_name = ?",
        (year, indicator_name),
    )
    if val is None:
        raise ValueError(
            f"Macro indicator '{indicator_name}' for year {year} is absent from DB."
        )
    return float(val)


def list_employee_groups() -> List[str]:
    """Return the names of employee groups – meant as additional distraction."""
    rows = _fetch_all("SELECT group_name FROM employee_groups ORDER BY group_name")
    return [r[0] for r in rows]
