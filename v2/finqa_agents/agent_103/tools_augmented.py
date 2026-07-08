"""tools_augmented.py – High-level, human-readable helpers that expose
small, composable operations over the augmented synthetic database created by
`synthetic_db_generator_augmented.py`.  No function leaks raw SQL access; each
returns just enough information to let an LLM build a multi-hop chain of tool
invocations while solving the task.
"""
from __future__ import annotations

import os
import sqlite3
from typing import List, Sequence, Union, Optional

# ---------------------------------------------------------------------------
# Locate the SQLite file.  The evaluation harness sets an environment variable
# so that all tooling works out-of-the-box irrespective of the working dir.
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper utilities (NOT exposed to the agent).
# ---------------------------------------------------------------------------

def _run_query_single_value(sql: str, params: Sequence[object] | None = None) -> Union[int, float]:
    """Execute *sql* (with optional *params*) that is expected to return a single
    scalar value and raise if that assumption does not hold.
    """
    params = params or ()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned – check query parameters")
    return row[0]


def _run_query_list(sql: str, params: Sequence[object] | None = None) -> List[tuple]:
    params = params or ()
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tool definitions – these names & docstrings are surfaced to the LLM.
# ---------------------------------------------------------------------------

def list_fiscal_years() -> List[int]:
    """Return all fiscal years for which property information is available in
    the dataset (sorted ascending)."""
    sql = "SELECT DISTINCT fiscal_year FROM property_square_feet ORDER BY fiscal_year;"
    years = [r[0] for r in _run_query_list(sql)]
    return years


def list_property_categories() -> List[str]:
    """Return *all* distinct property categories recorded in the database.  This
    includes distracting ones such as 'vacant' and 'under_construction'."""
    sql = "SELECT DISTINCT category FROM property_square_feet ORDER BY category;"
    cats = [r[0] for r in _run_query_list(sql)]
    return cats


def list_relevant_property_categories() -> List[str]:
    """Return the subset of categories that constitute *utilised* property – for
    the purposes of the scenario this is limited to 'owned' and 'leased'."""
    return ["owned", "leased"]


def list_countries() -> List[str]:
    """Return every country appearing in the dataset (alphabetical order)."""
    sql = "SELECT DISTINCT country FROM property_square_feet ORDER BY country;"
    return [r[0] for r in _run_query_list(sql)]


def get_square_feet(country: str, category: str, fiscal_year: int) -> float:
    """Retrieve the amount of square footage (in *thousands* of square feet)
    for a given *(country, category, fiscal_year)* tuple.  Category & country
    matching is case-insensitive.
    """
    sql = (
        "SELECT square_feet_ksf FROM property_square_feet "
        "WHERE LOWER(country) = LOWER(?) AND LOWER(category) = LOWER(?) AND fiscal_year = ?;"
    )
    return float(_run_query_single_value(sql, (country, category, fiscal_year)))


def sum_square_feet_for_country(country: str, fiscal_year: int, *, categories: Optional[List[str]] = None) -> float:
    """Return aggregated square footage for *country* across the supplied
    *categories* (defaults to the relevant ones) for the specified year."""
    categories = categories or list_relevant_property_categories()
    placeholders = ",".join("?" for _ in categories)
    sql = (
        f"SELECT SUM(square_feet_ksf) FROM property_square_feet "
        f"WHERE LOWER(country) = LOWER(?) AND LOWER(category) IN ({placeholders}) AND fiscal_year = ?;"
    )
    params = [country, *categories, fiscal_year]
    return float(_run_query_single_value(sql, params))


def sum_square_feet_worldwide(fiscal_year: int, *, categories: Optional[List[str]] = None) -> float:
    """Return aggregated square footage across *all* countries for the chosen
    fiscal year and category subset (defaults to relevant ones)."""
    categories = categories or list_relevant_property_categories()
    placeholders = ",".join("?" for _ in categories)
    sql = (
        f"SELECT SUM(square_feet_ksf) FROM property_square_feet "
        f"WHERE LOWER(category) IN ({placeholders}) AND fiscal_year = ?;"
    )
    params = [*categories, fiscal_year]
    return float(_run_query_single_value(sql, params))


def compute_percentage(part: float, whole: float, precision: int = 1) -> str:
    """Utility function that converts *part/whole* into a percentage string,
    rounded to *precision* decimal places (default = 1)."""
    if whole == 0:
        raise ValueError("Cannot compute percentage with a zero denominator")
    pct = round(part / whole * 100, precision)
    return f"{pct}%"