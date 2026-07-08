"""
Augmented toolset wrapping the *augmented* version of the synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The design goals are:
1. Expose the information required to compute the answer but *only* through a
   higher-level API that forces the agent to perform multiple hops.
2. Provide a handful of extra utilities that are **not** needed for the target
   question to increase the search/decision space (potential distractions).

Important implementation notes
------------------------------
* All public helpers are documented so that a language model can understand
  what each one does.
* Direct, raw SQL access is **not** provided – every interaction is funneled
  through small abstractions.
* The database file name is hard-coded (same value that the generator uses) so
  the tools work out-of-the-box.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# GLOBALS
# ---------------------------------------------------------------------------

DB_PATH = Path("synthetic_finance.db")  # produced by the augmented generator

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run *query* on the SQLite DB and return *all* rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple = () ) -> Tuple:
    """Run *query* and return the first row, raising if none found."""
    rows = _fetchall(query, params)
    if not rows:
        raise RuntimeError("No data found for given parameters")
    return rows[0]

# ---------------------------------------------------------------------------
#                   PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

########################
#  Primary rent tools  #
########################

def list_rent_categories() -> List[str]:
    """Return the names of all available rent categories (e.g. "percentage")."""
    rows = _fetchall("SELECT name FROM rent_categories ORDER BY name")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Return the internal numeric ID for a given *category_name*.

    Example: get_category_id("percentage") -> 1
    """
    (cat_id,) = _fetchone(
        "SELECT id FROM rent_categories WHERE name = ?",
        (category_name, ),
    )
    return cat_id


def list_years_for_category(category_name: str) -> List[int]:
    """List every fiscal year for which we have data for *category_name*."""
    cat_id = get_category_id(category_name)
    rows = _fetchall(
        "SELECT DISTINCT year FROM rent_amounts WHERE category_id = ? ORDER BY year DESC",
        (cat_id,),
    )
    return [r[0] for r in rows]


def get_rent_amount_by_year_and_category(year: int, category_name: str) -> int:
    """Return the amount-in-thousands for the specified *year* & *category_name*."""
    cat_id = get_category_id(category_name)
    (amount,) = _fetchone(
        "SELECT amount_thousands FROM rent_amounts WHERE year = ? AND category_id = ?",
        (year, cat_id),
    )
    return amount


def sum_amounts(amounts: List[int]) -> int:
    """Return the sum of all integers in *amounts*. Convenience arithmetic helper."""
    return sum(amounts)

##########################################
#  Supplementary / potentially distracting tools  #
##########################################

def get_misc_financial_metric(year: int, metric: str) -> float:
    """Return a *misc* financial metric (e.g. EBITDA) for a given year.
    This information is IRRELEVANT for the current task but could be useful in
    other settings.
    """
    (val,) = _fetchone(
        "SELECT value FROM misc_financials WHERE fiscal_year = ? AND metric = ?",
        (year, metric),
    )
    return float(val)


def calculate_average_metric(metric: str, start_year: int, end_year: int) -> float:
    """Return the average value of *metric* over the [start_year, end_year] range."""
    if start_year > end_year:
        start_year, end_year = end_year, start_year  # swap
    rows = _fetchall(
        "SELECT value FROM misc_financials WHERE fiscal_year BETWEEN ? AND ? AND metric = ?",
        (start_year, end_year, metric),
    )
    if not rows:
        raise RuntimeError("No metric data for given range")
    values = [r[0] for r in rows]
    return sum(values) / len(values)

__all__ = [
    # core rent tools
    "list_rent_categories",
    "get_category_id",
    "list_years_for_category",
    "get_rent_amount_by_year_and_category",
    "sum_amounts",
    # distractions
    "get_misc_financial_metric",
    "calculate_average_metric",
]
