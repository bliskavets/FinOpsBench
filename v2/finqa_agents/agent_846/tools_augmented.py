#!/usr/bin/env python3
"""
A richer collection of helper functions ("tools") that sit on top of the
augmented synthetic SQLite database produced by
``synthetic_db_generator_augmented.py``.

The idea is to expose *several* small, purpose-built utilities rather than one
monolithic "give me the answer" function.  A capable agent will have to chain
multiple calls to arrive at the solution.  Some functions are deliberately
orthogonal / distractors so that tool selection itself becomes part of the
reasoning challenge.

All functions are pure and side-effect free (read-only DB access).  They raise
exceptions with helpful messages when invoked with invalid arguments so that
an agent can probe and recover if necessary.

--------------------------------------------------------------------------
Overview of the available tools
--------------------------------------------------------------------------
1. list_assumption_categories() -> list[str]
   Return every assumption *category* present in the database (e.g. "Discount
   rate").  Useful as an initial discovery step.

2. list_assumption_changes_for_category(category_name: str) -> list[str]
   Given an exact category name (case sensitive), list all assumption-change
   descriptors that belong to it.

3. list_fiscal_years_for_change(change_description: str) -> list[int]
   Discover for which fiscal years a particular assumption change has an
   associated impact figure.

4. get_impact_for_change_and_year(change_description: str,
                                  fiscal_year: int) -> float
   Retrieve the numeric impact (in millions of USD) for *one* change in *one*
   fiscal year.

5. get_latest_fiscal_year() -> int
   Convenience helper; simply returns the maximum fiscal year available in the
   database (currently 2015).  An agent can call this first if it does not
   know which period is the most recent.

6. compare_impacts(value_a: float, value_b: float) -> str
   Tiny arithmetic helper returning "greater", "less" or "equal".

7. get_average_impact_for_category(category_name: str, fiscal_year: int) -> float
   (Distractor) Aggregate helper: average of *all* impacts in a category for a
   given fiscal year.  **Not** needed for the target question but may look
   attractive.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# ---------------------------------------------------------------------------
# Internal utilities
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")  # same default as generator scripts


def _get_connection():
    """Return a read-only SQLite connection to the augmented DB."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database at '{_DB_PATH.resolve()}', but it does not exist."
        )
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ---------------------------------------------------------------------------
# Exposed helper functions (the actual "tools")
# ---------------------------------------------------------------------------

def list_assumption_categories() -> List[str]:
    """Return all category names available (sorted alphabetically)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT category_name FROM assumption_categories ORDER BY 1;")
        return [row[0] for row in cur.fetchall()]


def list_assumption_changes_for_category(category_name: str) -> List[str]:
    """List every assumption-change description that belongs to *category_name*."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ac.change_description
            FROM assumption_changes ac
            JOIN assumption_categories c ON c.id = ac.category_id
            WHERE c.category_name = ?
            ORDER BY ac.change_description;
            """,
            (category_name,),
        )
        rows = cur.fetchall()
    if not rows:
        raise ValueError(
            f"No assumption changes found for category '{category_name}'."
        )
    return [r[0] for r in rows]


def list_fiscal_years_for_change(change_description: str) -> List[int]:
    """Return the fiscal years for which *change_description* has data."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pi.fiscal_year
            FROM pension_expense_impacts pi
            JOIN assumption_changes ac ON ac.id = pi.assumption_change_id
            WHERE ac.change_description = ?
            ORDER BY pi.fiscal_year;
            """,
            (change_description,),
        )
        years = [row[0] for row in cur.fetchall()]
    if not years:
        raise ValueError(
            f"No fiscal-year data found for assumption change '{change_description}'."
        )
    return years


def get_impact_for_change_and_year(change_description: str, fiscal_year: int) -> float:
    """Return the numeric impact (in millions) for one change in one year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT pi.impact_millions
            FROM pension_expense_impacts pi
            JOIN assumption_changes ac ON ac.id = pi.assumption_change_id
            WHERE ac.change_description = ?
              AND pi.fiscal_year = ?;
            """,
            (change_description, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No impact found for '{change_description}' in fiscal year {fiscal_year}."
        )
    return float(row[0])


def get_latest_fiscal_year() -> int:
    """Return the maximum fiscal year present in the data set."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT MAX(fiscal_year) FROM pension_expense_impacts;")
        result = cur.fetchone()[0]
    if result is None:
        raise RuntimeError("Database contains no fiscal-year data.")
    return int(result)


def compare_impacts(value_a: float, value_b: float) -> str:
    """Compare two numbers and return 'greater', 'less' or 'equal'."""
    if value_a > value_b:
        return "greater"
    if value_a < value_b:
        return "less"
    return "equal"


def get_average_impact_for_category(category_name: str, fiscal_year: int) -> float:
    """Return the average impact (in millions) for *category_name* in *year*.
    This helper is – intentionally – *not* required for the target question
    but may appear tempting to a less careful agent.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT AVG(pi.impact_millions)
            FROM pension_expense_impacts pi
            JOIN assumption_changes ac ON ac.id = pi.assumption_change_id
            JOIN assumption_categories c ON c.id = ac.category_id
            WHERE c.category_name = ?
              AND pi.fiscal_year = ?;
            """,
            (category_name, fiscal_year),
        )
        avg_val = cur.fetchone()[0]
    if avg_val is None:
        raise ValueError(
            f"No data to compute average for category '{category_name}' in {fiscal_year}."
        )
    return float(avg_val)


# ---------------------------------------------------------------------------
# Simple CLI demo / self-test (not part of the tool interface)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("Categories:", list_assumption_categories())
    latest = get_latest_fiscal_year()
    print("Latest fiscal year:", latest)
    dr_cat = "Discount rate"
    dr_changes = list_assumption_changes_for_category(dr_cat)
    print(f"Assumption changes for '{dr_cat}':", dr_changes)
    first_dr_change = dr_changes[0]
    years = list_fiscal_years_for_change(first_dr_change)
    print(f"Years for '{first_dr_change}':", years)
    impact = get_impact_for_change_and_year(first_dr_change, latest)
    print("Impact:", impact)
