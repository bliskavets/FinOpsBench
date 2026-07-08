"""tools_augmented.py
================================
Augmented toolset for interacting with the **augmented** synthetic
finance database produced by *synthetic_db_generator_augmented.py*.

The agent will see ONLY the public callables defined below.  Direct SQL
is never exposed.  Some tools are essential for answering the target
question, while others are intentionally irrelevant or only partially
useful so as to increase reasoning complexity.

All public functions include rich doc-strings so a language-model agent
can understand their purpose.
"""

from __future__ import annotations

import sqlite3
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed – their names are prefixed with an underscore)
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default path created by the DB generator


def _connect():
    """Create a new read-only connection to the local SQLite database."""
    # Using URI mode to enforce read-only for extra safety.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# Simple memoisation so the agent cannot call an expensive query a million times
# and hit the time limit.
_cache: Dict[Tuple[str, Tuple], List[sqlite3.Row]] = {}


def _cached_query(query: str, params: Tuple) -> List[sqlite3.Row]:
    key = (query, params)
    if key in _cache:
        return _cache[key]
    conn = _connect()
    conn.row_factory = sqlite3.Row
    cur = conn.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    _cache[key] = rows
    return rows


# ---------------------------------------------------------------------------
#  PUBLIC TOOLING API
# ---------------------------------------------------------------------------

# --- Core tools (useful for the correct reasoning path) --------------------


def get_movement_type_id(movement_name: str) -> int:
    """Return the internal *type_id* for a given movement name.

    While not strictly required to answer the main question, agents may
    find it convenient to discover the numeric identifier in order to
    perform subsequent filtered queries.
    """
    rows = _cached_query(
        "SELECT type_id FROM movement_types WHERE name = ?;", (movement_name.lower(),)
    )
    if not rows:
        raise ValueError(f"Unknown movement type '{movement_name}'.")
    return int(rows[0]["type_id"])


def get_absolute_amount_for_movement(year: int, movement_name: str) -> float:
    """Return the *absolute* (always positive) amount for the specified
    movement in the given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g. 2016).
    movement_name : str
        Human-readable movement name (e.g. "reductions").  The lookup is
        case-insensitive.
    """
    query = (
        "SELECT vm.absolute_amount "
        "FROM valuation_movements AS vm "
        "JOIN movement_types AS mt ON vm.type_id = mt.type_id "
        "WHERE vm.fiscal_year = ? AND LOWER(mt.name) = LOWER(?)"
    )
    rows = _cached_query(query, (year, movement_name))
    if not rows:
        raise ValueError(
            f"No absolute amount found for movement '{movement_name}' in fiscal year {year}."
        )
    return float(rows[0]["absolute_amount"])


def compute_percentage_change(original_value: float, new_value: float) -> float:
    """Compute percentage change from *original_value* to *new_value*.

    (new − original) / original × 100
    """
    if original_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a base of zero.")
    return (new_value - original_value) / original_value * 100.0


# --- Aggregation / convenience wrappers ------------------------------------


def get_reductions_series(start_year: int, end_year: int) -> Dict[int, float]:
    """Return a dictionary mapping each year in [start_year, end_year] to the
    *absolute* amount of valuation allowance *reductions*.

    Useful for agents that prefer to retrieve many points in a single hop.
    """
    if end_year < start_year:
        raise ValueError("end_year must be >= start_year")
    query = (
        "SELECT vm.fiscal_year, vm.absolute_amount "
        "FROM valuation_movements AS vm "
        "JOIN movement_types AS mt ON vm.type_id = mt.type_id "
        "WHERE vm.fiscal_year BETWEEN ? AND ? AND LOWER(mt.name) = 'reductions'"
    )
    rows = _cached_query(query, (start_year, end_year))
    return {int(r["fiscal_year"]): float(r["absolute_amount"]) for r in rows}


def compute_percentage_change_for_movement(
    movement_name: str, start_year: int, end_year: int
) -> float:
    """Convenience wrapper that fetches the two absolute amounts for the
    given *movement_name* and returns the percentage change.

    This wrapper sits a level above *get_absolute_amount_for_movement* and
    *compute_percentage_change*, giving the agent another path to obtain
    the answer in **one** extra hop.
    """
    original = get_absolute_amount_for_movement(start_year, movement_name)
    new = get_absolute_amount_for_movement(end_year, movement_name)
    return compute_percentage_change(original, new)


# --- Distraction / auxiliary tools (not needed for the question) ----------


def list_all_movement_types() -> List[str]:
    """Return the list of all movement type names present in the database."""
    rows = _cached_query("SELECT name FROM movement_types ORDER BY name;", tuple())
    return [r["name"] for r in rows]


def get_acquisition_details(company_name: str) -> Optional[Tuple[int, float]]:
    """Provide (fiscal_year, purchase_price) for a given acquisition target.
    If the company is not found, returns ``None``.
    """
    rows = _cached_query(
        "SELECT fiscal_year, purchase_price FROM acquisitions WHERE LOWER(company) = LOWER(?);",
        (company_name.lower(),),
    )
    if not rows:
        return None
    fy, price = rows[0]
    return int(fy), float(price)


def get_tax_credit_carryforward(year: int) -> float:
    """Return the total amount of state tax credit carryforwards for *year*.
    This function is irrelevant for the primary question but exists to
    distract careless agents.
    """
    rows = _cached_query(
        "SELECT amount FROM tax_credit_carryforwards WHERE fiscal_year = ?;", (year,)
    )
    if not rows:
        raise ValueError(f"No carryforward data for fiscal year {year}.")
    # There is exactly one row per year in the current generator.
    return float(rows[0]["amount"])


# ---------------------------------------------------------------------------
# End of public API
# ---------------------------------------------------------------------------
