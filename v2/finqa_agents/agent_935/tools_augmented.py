"""tools_augmented.py

High-level domain tools built on top of the *augmented* synthetic_finance.db
schema produced by *synthetic_db_generator_augmented.py*.

The file purposely exposes only business-oriented helper functions.  The low-
level SQL machinery is completely hidden from the outside world so that an
agent needs to reason with the provided abstractions instead of running raw
queries.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Optional

DB_NAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _connect():
    db_path = Path(DB_NAME)
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file '{DB_NAME}' not found.  Did you run the DB generator?"
        )
    return sqlite3.connect(str(db_path))


def _get_year_id(cur: sqlite3.Cursor, fiscal_year: int) -> int:
    cur.execute("SELECT year_id FROM years WHERE fiscal_year = ?;", (fiscal_year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Fiscal year {fiscal_year} not present in database.")
    return row[0]


def _get_category_id(cur: sqlite3.Cursor, category_name: str) -> int:
    cur.execute(
        "SELECT category_id FROM cf_categories WHERE lower(name) = lower(?);",
        (category_name,),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Cash-flow category '{category_name}' not found.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tool-functions
# ---------------------------------------------------------------------------

def list_available_fiscal_years() -> List[int]:
    """Return the list of fiscal years for which *any* cash-flow data exists."""
    con = _connect()
    cur = con.cursor()
    cur.execute("SELECT fiscal_year FROM years ORDER BY fiscal_year;")
    years = [row[0] for row in cur.fetchall()]
    con.close()
    return years


def list_cash_flow_classifications() -> List[str]:
    """Return the set of top-level cash-flow classifications (e.g. operating)."""
    con = _connect()
    cur = con.cursor()
    cur.execute("SELECT DISTINCT classification FROM cf_categories ORDER BY classification;")
    classes = [row[0] for row in cur.fetchall()]
    con.close()
    return classes


def list_categories_for_year(
    fiscal_year: int,
    *,
    classification: Optional[str] = None,
) -> List[str]:
    """Return the category *names* that have data for *fiscal_year*.

    Parameters
    ----------
    fiscal_year : int
        Target fiscal year (e.g. 2019).
    classification : str, optional
        If provided, restrict the list to categories whose *classification*
        column matches the given value (case-insensitive).
    """
    con = _connect()
    cur = con.cursor()

    cur.execute(
        """
        SELECT c.name
          FROM cf_categories AS c
          JOIN annual_cash_flows AS f   ON f.category_id = c.category_id
          JOIN years            AS y   ON y.year_id     = f.year_id
         WHERE y.fiscal_year = ?
        """
        + (" AND lower(c.classification) = lower(?)" if classification else ""),
        (fiscal_year,) if classification is None else (fiscal_year, classification),
    )
    names = [row[0] for row in cur.fetchall()]
    con.close()
    return names


def get_cash_flow_amount(category_name: str, fiscal_year: int) -> float:
    """Return the *amount_mm* for (*category_name*, *fiscal_year*).

    A positive number indicates a source of cash, a negative number a use of
    cash.  Values are in **millions** of the reporting currency.
    """
    con = _connect()
    cur = con.cursor()

    yr_id = _get_year_id(cur, fiscal_year)
    cat_id = _get_category_id(cur, category_name)

    cur.execute(
        """
        SELECT amount_mm
          FROM annual_cash_flows
         WHERE year_id = ? AND category_id = ?;
        """,
        (yr_id, cat_id),
    )
    row = cur.fetchone()
    con.close()
    if row is None:
        raise ValueError(
            f"No cash-flow figure for category '{category_name}' in fiscal {fiscal_year}."
        )
    return float(row[0])


def sum_cash_flows(category_names: List[str], fiscal_year: int) -> float:
    """Return the arithmetic sum of *category_names* for the given *fiscal_year*.

    Convenience wrapper that repeatedly calls *get_cash_flow_amount* and adds
    the results.  The final figure is rounded to one decimal place, mirroring
    the original disclosure precision.
    """
    total = 0.0
    for name in category_names:
        total += get_cash_flow_amount(name, fiscal_year)
    return round(total, 1)


def search_categories(keyword: str) -> List[str]:
    """Return all category names whose text **contains** *keyword* (case-insensitive)."""
    con = _connect()
    cur = con.cursor()
    pattern = f"%{keyword.lower()}%"
    cur.execute(
        "SELECT name FROM cf_categories WHERE lower(name) LIKE ? ORDER BY name;", (pattern,)
    )
    names = [row[0] for row in cur.fetchall()]
    con.close()
    return names

# ---------------------------------------------------------------------------
# README for human developers (not part of the tool interface)
# ---------------------------------------------------------------------------
# The intentionally generic surface area encourages multi-hop reasoning:
#   1. discover which categories matter (e.g. via *search_categories* or by
#      filtering classifications)
#   2. fetch each individual amount
#   3. aggregate them through *sum_cash_flows*
#
# Along the way, several distracting categories share the same classification
# but are not relevant to the *net-change-in-cash* computation.
