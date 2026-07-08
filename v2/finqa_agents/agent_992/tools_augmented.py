"""tools_augmented.py – richer toolset for the *augmented* synthetic finance DB

Every public function defined in this file is available to the agent.  Internally
we keep a few helper functions (prefixed with an underscore) that are *not*
exposed.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict

# ---------------------------------------------------------------------------
# Global constant – path to the SQLite DB produced by
# `synthetic_db_generator_augmented.py`.
# ---------------------------------------------------------------------------
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###########################################################################
# Internal helpers (NOT exposed)                                           #
###########################################################################

def _connect():
    """Return a *new* SQLite connection (auto-closes on GC)."""
    return sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)


def _get_single_value(query: str, params=()):
    """Run a query that is expected to yield exactly one row / one column."""
    with _connect() as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data returned for query parameters: %s" % (params,))
    return row[0]


def _get_rows(query: str, params=()) -> List[sqlite3.Row]:
    with _connect() as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute(query, params)
        rows = cur.fetchall()
    return rows

###########################################################################
# PUBLIC TOOLS                                                             #
###########################################################################

# ---------------------------------------------------------------------------
# Reference data helpers
# ---------------------------------------------------------------------------

def list_companies() -> List[str]:
    """Return a list of company names present in the database."""
    rows = _get_rows("SELECT name FROM companies ORDER BY name")
    return [r["name"] for r in rows]


def list_fiscal_years(company: str) -> List[int]:
    """List *calendar* years for which `company` has obligations recorded."""
    query = (
        """
        SELECT DISTINCT fy.year
          FROM obligations o
          JOIN companies c ON c.id = o.company_id
          JOIN fiscal_years fy ON fy.id = o.fiscal_year_id
         WHERE c.name = ?
         ORDER BY fy.year
        """
    )
    rows = _get_rows(query, (company,))
    return [r["year"] for r in rows]


def list_obligation_categories(company: str, core_only: bool = True) -> List[str]:
    """Return the obligation categories recorded for `company`.
    If *core_only* is **True** (default) only the categories marked as "core"
    in the schema will be returned, otherwise *all* categories are listed.
    """
    query = (
        """
        SELECT DISTINCT oc.name
          FROM obligations o
          JOIN companies c  ON c.id  = o.company_id
          JOIN obligation_categories oc ON oc.id = o.category_id
         WHERE c.name = ? {and_clause}
         ORDER BY oc.name
        """
    )
    and_clause = "AND oc.is_core = 1" if core_only else ""
    rows = _get_rows(query.format(and_clause=and_clause), (company,))
    return [r["name"] for r in rows]


# ---------------------------------------------------------------------------
# Obligation amount accessors                                               #
# ---------------------------------------------------------------------------

def get_obligation_amount(company: str, year: int, category: str) -> float:
    """Return the *amount* (in millions) for a given `company`, `year`, `category`."""
    query = (
        """
        SELECT o.amount
          FROM obligations o
          JOIN companies c        ON c.id        = o.company_id
          JOIN fiscal_years fy    ON fy.id       = o.fiscal_year_id
          JOIN obligation_categories oc ON oc.id = o.category_id
         WHERE c.name = ?
           AND fy.year = ?
           AND oc.name = ?
        """
    )
    return float(_get_single_value(query, (company, year, category)))


def get_total_obligations(company: str, year: int) -> float:
    """Shortcut for retrieving the *total* contractual obligations (in millions)."""
    return get_obligation_amount(company, year, "total")


def get_core_obligation_categories() -> List[str]:
    """Return the list of categories flagged as *core* in the schema."""
    rows = _get_rows("SELECT name FROM obligation_categories WHERE is_core = 1 ORDER BY name")
    return [r["name"] for r in rows]


# ---------------------------------------------------------------------------
# Convenience / composite tools – may or may not be useful to the agent     #
# ---------------------------------------------------------------------------

def list_company_obligations(company: str, year: int, core_only: bool = True) -> Dict[str, float]:
    """Return a mapping *category → amount* for `company`/`year`.
    If *core_only* is **True** only categories flagged as core will be included.
    """
    categories = list_obligation_categories(company, core_only=core_only)
    return {cat: get_obligation_amount(company, year, cat) for cat in categories}


def calculate_percentage_of_category(company: str, year: int, category: str) -> float:
    """Return *percentage* that `category` represents out of the *total*
    obligations for the specified `company` and `year`.
    The value is returned as a float **without rounding** (e.g. 75.999...).
    """
    total = get_total_obligations(company, year)
    part = get_obligation_amount(company, year, category)
    return (part / total) * 100.0


# ---------------------------------------------------------------------------
# Currency helper – completely irrelevant but available to distract         #
# ---------------------------------------------------------------------------

def get_currency_rate(code: str) -> float:
    """Return the USD exchange rate for the given currency `code` (e.g. 'EUR')."""
    return float(_get_single_value("SELECT usd_rate FROM currencies WHERE code = ?", (code.upper(),)))
