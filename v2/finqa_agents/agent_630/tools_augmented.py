import sqlite3
from typing import List, Optional

"""
This module defines a richer set of *tools* sitting on top of the
`synthetic_finance.db` produced by `synthetic_db_generator_augmented.py`.
The goal is to expose a handful of high-level, human-readable functions that a
reasoning agent can chain together to eventually answer questions about the
financial scenario.

We purposefully provide both *relevant* helpers (needed for the correct
solution path) and several *distractor* helpers (plausible but not necessary),
so that tool selection itself becomes part of the challenge.
"""

DB_PATH = "synthetic_finance.db"  # default location

###############################################################################
# Low-level internal helpers (NOT exposed to the agent)                      #
###############################################################################

def _fetch_one(query: str, params: tuple):
    """Utility: execute a query that should return a single row with single col."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Return list of rows for the query."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

###############################################################################
# Public tools exposed to the agent                                          #
###############################################################################

def list_all_adjustment_types() -> List[str]:
    """Return a list with the *names* of all adjustment types stored in the DB."""
    rows = _fetch_all("SELECT name FROM adjustment_types ORDER BY name;", ())
    return [r[0] for r in rows]


def search_adjustment_types(keyword: str) -> List[str]:
    """Find adjustment type names that contain the given keyword (case-insensitive)."""
    kw = f"%{keyword.lower()}%"
    rows = _fetch_all(
        "SELECT name FROM adjustment_types WHERE LOWER(name) LIKE ? ORDER BY name;",
        (kw,),
    )
    return [r[0] for r in rows]


def get_adjustment_amount(year: int, adjustment_type_name: str) -> float:
    """Return the amount (in millions USD) for a given adjustment type and year.

    Raises ValueError if either the year or the adjustment type is not found,
    or if the (year, type) pair does not exist in the data.
    """
    # Resolve year → id
    year_id = _fetch_one("SELECT id FROM years WHERE calendar_year = ?;", (year,))
    if year_id is None:
        raise ValueError(f"Year {year} not present in the database.")

    # Resolve adjustment_type_name → id
    adj_id = _fetch_one(
        "SELECT id FROM adjustment_types WHERE name = ?;", (adjustment_type_name,)
    )
    if adj_id is None:
        raise ValueError(f"Adjustment type '{adjustment_type_name}' not found.")

    # Fetch value
    amount = _fetch_one(
        """
        SELECT amount_musd
        FROM adjustment_values
        WHERE year_id = ? AND adjustment_type_id = ?;
        """,
        (year_id, adj_id),
    )
    if amount is None:
        raise ValueError(
            f"No amount recorded for year {year} and adjustment '{adjustment_type_name}'."
        )
    return float(amount)


def compute_percent_change(old_value: float, new_value: float, precision: int = 1) -> str:
    """Return the percentage change from old_value → new_value.

    The result is rounded to `precision` decimal places and returned **as a
    string** with a trailing percent sign, e.g. "1.9%".
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percent change.")
    percent = (new_value - old_value) / old_value * 100.0
    return f"{percent:.{precision}f}%"

# ---------------------------------------------------------------------------
# The following helpers are *plausible* but NOT required to solve the target
# task. They exist to widen the action space for the agent.
# ---------------------------------------------------------------------------

def get_subsidiary_capital_surplus(region_name: str, year: int) -> float:
    """Return the statutory capital & surplus for a subsidiary region in a year."""
    # Resolve ids
    region_id = _fetch_one(
        "SELECT id FROM subsidiary_regions WHERE name = ?;", (region_name,)
    )
    if region_id is None:
        raise ValueError(f"Unknown subsidiary region '{region_name}'.")

    year_id = _fetch_one("SELECT id FROM years WHERE calendar_year = ?;", (year,))
    if year_id is None:
        raise ValueError(f"Year {year} not present in the database.")

    amount = _fetch_one(
        """
        SELECT capital_surplus_musd
        FROM subsidiary_statutory_data
        WHERE year_id = ? AND region_id = ?;
        """,
        (year_id, region_id),
    )
    if amount is None:
        raise ValueError(
            f"No capital & surplus data for region '{region_name}' in {year}."
        )
    return float(amount)


def compute_difference(value_a: float, value_b: float) -> float:
    """Simple arithmetic helper returning value_b – value_a (could mislead!)."""
    return value_b - value_a
