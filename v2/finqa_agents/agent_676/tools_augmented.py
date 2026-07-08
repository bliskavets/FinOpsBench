"""tools_augmented.py

A richer collection of *tool* functions that operate on the **augmented**
SQLite database produced by ``synthetic_db_generator_augmented.py``.
Every helper hides the raw SQL and returns plain Python primitives so that
an agent can reason with them.  The set purposefully contains some extra
utilities that are **not** strictly required to answer the current question –
this additional surface makes the environment more challenging because an
agent has to decide which calls are actually useful.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent) --------------------------------
# ---------------------------------------------------------------------------

_DEFAULT_DB_PATH = "synthetic_finance.db"


def _get_db_path() -> str:
    """Return the path to the SQLite database.  An env-var may override."""
    return os.getenv("SYNTHETIC_FINANCE_DB", _DEFAULT_DB_PATH)


class _DB:
    """Context-manager that yields a *read-only* SQLite connection."""

    def __enter__(self) -> sqlite3.Connection:  # noqa: D401
        con = sqlite3.connect(_get_db_path())
        con.row_factory = sqlite3.Row
        return con

    def __exit__(self, exc_type, exc_val, exc_tb):  # noqa: D401
        return False  # propagate any exception


# ---------------------------------------------------------------------------
# Public *tool* functions ----------------------------------------------------
# ---------------------------------------------------------------------------
# NOTE: Every public function has a concise doc-string because that is all the
#       information the agent will see when it inspects the tool catalogue.
# ---------------------------------------------------------------------------


def list_capex_categories() -> List[str]:
    """Return a sorted list with the names of all *capital-expenditure* categories."""
    query = "SELECT name FROM capex_categories ORDER BY name;"
    with _DB() as con:
        return [row["name"] for row in con.execute(query)]


def list_event_types() -> List[str]:
    """Return the distinct event types recorded in *capex_events* (e.g. addition, sale)."""
    query = "SELECT DISTINCT event_type FROM capex_events ORDER BY event_type;"
    with _DB() as con:
        return [row["event_type"] for row in con.execute(query)]


# ---------------------------------------------------------------------------
# Focused *getter* helpers
# ---------------------------------------------------------------------------


def _category_id(con: sqlite3.Connection, category: str) -> Optional[int]:
    row = con.execute(
        "SELECT id FROM capex_categories WHERE lower(name) = lower(?)", (category,)
    ).fetchone()
    return None if row is None else int(row["id"])


def get_total_amount_for_category_year_event(
    category: str, year: int, event_type: str
) -> float:
    """Return the *total* amount (float, USD millions) for a given combination.

    The amount is the *sum* of all matching capex events.  If no rows exist the
    function returns ``0.0`` instead of ``None`` so that the caller can use the
    value in arithmetic expressions without additional checks.
    """
    query = """
        SELECT SUM(amount) AS total
        FROM   capex_events e
        JOIN   capex_categories c ON c.id = e.category_id
        WHERE  lower(c.name) = lower(?)
          AND  e.year = ?
          AND  lower(e.event_type) = lower(?)
    """
    with _DB() as con:
        row = con.execute(query, (category, year, event_type)).fetchone()
        return 0.0 if row is None or row["total"] is None else float(row["total"])


# Convenience wrappers (these are what an *agent* is expected to use) --------

def get_total_additions_for_category(category: str, year: int) -> float:
    """Return total *additions* for the requested category & year."""
    return get_total_amount_for_category_year_event(category, year, "addition")


def get_total_sales_for_category(category: str, year: int) -> float:
    """Return total *sales / proceeds* for the requested category & year."""
    return get_total_amount_for_category_year_event(category, year, "sale")


def get_total_impairments_for_category(category: str, year: int) -> float:
    """Return total *impairments* for the requested category & year (may be 0)."""
    return get_total_amount_for_category_year_event(category, year, "impairment")


# ---------------------------------------------------------------------------
# Year-level helpers
# ---------------------------------------------------------------------------


def get_yearly_net_capex(year: int) -> float:
    """Return the *net* capex (additions − sales) that has been pre-calculated for a year."""
    query = "SELECT net_amount FROM yearly_net_capex WHERE year = ?;"
    with _DB() as con:
        row = con.execute(query, (year,)).fetchone()
        if row is None:
            raise RuntimeError(f"No pre-computed net capex for year {year}.")
        return float(row["net_amount"])


def get_yearly_gross_additions(year: int) -> float:
    """Return the *sum* of all additions across *all* categories for the given year."""
    query = "SELECT SUM(amount) AS total FROM capex_events WHERE year = ? AND event_type = 'addition';"
    with _DB() as con:
        row = con.execute(query, (year,)).fetchone()
        return 0.0 if row is None or row["total"] is None else float(row["total"])


# ---------------------------------------------------------------------------
# Generic helper for arithmetic (same as in the minimal tool set) ------------
# ---------------------------------------------------------------------------


def compute_percentage(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Return *numerator / denominator* expressed as percentage, rounded."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot compute percentage.")
    return round(numerator / denominator * 100, decimals)


# ---------------------------------------------------------------------------
# What should be importable when a user does `from tools_augmented import *`
# ---------------------------------------------------------------------------

__all__ = [
    # Discovery helpers
    "list_capex_categories",
    "list_event_types",
    # Category/year specific
    "get_total_amount_for_category_year_event",
    "get_total_additions_for_category",
    "get_total_sales_for_category",
    "get_total_impairments_for_category",
    # Year-aggregated
    "get_yearly_net_capex",
    "get_yearly_gross_additions",
    # Arithmetic
    "compute_percentage",
]
