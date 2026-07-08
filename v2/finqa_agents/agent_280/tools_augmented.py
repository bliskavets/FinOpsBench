"""
tools_augmented.py
-------------------
A richer collection of helper utilities that sit on top of the *augmented* SQLite
schema produced by `synthetic_db_generator_augmented.py`.

The public API is intentionally split into several granular tools so that an
agent has to perform **multiple hops** to arrive at the final numbers.  At the
same time, a couple of higher-level convenience wrappers are provided – making
it *possible* (but not mandatory) to solve the task in a shorter path.  Several
completely irrelevant helper functions are also exported to serve as decoys.

All monetary amounts are returned as **positive integers**.  The low-level
primitive `get_depreciation_amount` works with the primary keys of the
reference tables, whereas the higher-level wrappers accept business-oriented
arguments such as calendar year or category name.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")  # The default location created by the DB generator


def _require_db(path: Path = _DB_PATH):
    if not path.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{path.resolve()}'. Run "
            "synthetic_db_generator_augmented.py first."
        )


def _query_single_value(sql: str, params: Tuple) -> int:
    """Run a query that is expected to yield exactly one row with a single
    numeric column, returning that column as *int*."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Query returned no rows for parameters {params!r}")
        return int(row[0])


# ---------------------------------------------------------------------------
# Core low-level tools (granular, require PKs)
# ---------------------------------------------------------------------------

def get_depreciation_amount(year_id: int, category_id: int, unit: str = "thousand_usd") -> int:
    """Return the *amount* (positive integer) stored in `depreciation_entry`
    for the given combination of *(year_id, category_id, unit)*.

    Parameters
    ----------
    year_id : int
        Primary key from the `fiscal_year` table.
    category_id : int
        Primary key from the `depreciation_category` table.
    unit : str, default "thousand_usd"
        Unit filter.  In our dataset this is always `thousand_usd`, but the
        column is kept to mimic real-life schemas which often mix units.
    """
    sql = (
        "SELECT amount "
        "FROM   depreciation_entry "
        "WHERE  year_id = ? AND category_id = ? AND unit = ?"
    )
    return _query_single_value(sql, (year_id, category_id, unit))


# ---------------------------------------------------------------------------
# Mid-level lookup tools (resolve business keys → PKs)
# ---------------------------------------------------------------------------

def get_fiscal_year_id(calendar_year: int) -> int:
    """Translate a *calendar year* (e.g. 2009) into its corresponding primary
    key in the `fiscal_year` table."""
    sql = "SELECT id FROM fiscal_year WHERE calendar_year = ?"
    return _query_single_value(sql, (calendar_year,))


def get_depreciation_category_id(category_name: str) -> int:
    """Return the primary key for a depreciation *category* (e.g. ‘additions’)
    from the `depreciation_category` reference table."""
    sql = "SELECT id FROM depreciation_category WHERE name = ?"
    return _query_single_value(sql, (category_name,))


# ---------------------------------------------------------------------------
# High-level wrappers (business friendly – optional for an agent to use)
# ---------------------------------------------------------------------------

def get_additions_during_year(calendar_year: int) -> int:
    """Return the *additions* amount **for the given fiscal year**.

    Implementation detail: within the original SEC filing the row labelled
    ‘balance December 31 YYYY’ is *followed* by the additions/deductions that
    occurred **during the next year**.  The very small synthetic schema used
    earlier therefore keyed the 2009 numbers under 2008.  In order to spare an
    agent from reverse-engineering that quirk, this helper automatically maps
    *calendar_year* → *calendar_year − 1* at the database level so that the
    intuitive request `get_additions_during_year(2009)` returns 103 698.
    """
    previous_year_id = get_fiscal_year_id(calendar_year - 1)
    additions_cat_id = get_depreciation_category_id("additions")
    return get_depreciation_amount(previous_year_id, additions_cat_id)


def get_deductions_during_year(calendar_year: int) -> int:
    """Same mapping logic as `get_additions_during_year`, but for *deductions*."""
    previous_year_id = get_fiscal_year_id(calendar_year - 1)
    deductions_cat_id = get_depreciation_category_id("deductions")
    return get_depreciation_amount(previous_year_id, deductions_cat_id)


# ---------------------------------------------------------------------------
# Distraction / utility tools – *not* required for the correct answer
# ---------------------------------------------------------------------------

def list_available_years() -> List[int]:
    """Return a sorted list of all calendar years present in the database."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        rows = conn.execute("SELECT calendar_year FROM fiscal_year ORDER BY 1").fetchall()
    return [int(r[0]) for r in rows]


def list_depreciation_categories() -> List[str]:
    """Return all category names stored in the depreciation reference table."""
    _require_db()
    with sqlite3.connect(_DB_PATH) as conn:
        rows = conn.execute("SELECT name FROM depreciation_category ORDER BY 1").fetchall()
    return [r[0] for r in rows]


def get_property_disposal_total(calendar_year: int) -> int:
    """Sum *sale_price* across all property disposals in a given year.  Pure
    distraction – irrelevant to the asked question but useful to mislead an
    inattentive agent."""
    sql = (
        "SELECT COALESCE(SUM(sale_price), 0) "
        "FROM   property_disposals pd "
        "JOIN   fiscal_year fy ON fy.id = pd.year_id "
        "WHERE  fy.calendar_year = ?"
    )
    return _query_single_value(sql, (calendar_year,))


# ---------------------------------------------------------------------------
# Simple sanity check (manual execution)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Quick spot-check: the additions and deductions *for 2009* should give the
    # 773 % differential (rounded down).
    add_2009 = get_additions_during_year(2009)
    ded_2009 = get_deductions_during_year(2009)
    percent = int(((add_2009 / ded_2009) - 1) * 100)
    print("Additions 2009:", add_2009)
    print("Deductions 2009:", ded_2009)
    print("How bigger?", f"{percent}%")