"""
Tools for the *augmented* synthetic finance database.
-----------------------------------------------------
These helpers provide *indirect* access to the data that is required to
answer the question, plus a handful of distracting utilities that are not
needed for the correct reasoning chain.

The database schema is created by `synthetic_db_generator_augmented.py` and
contains the following key tables (summarised):

  categories      (category_id, name)
  reorg_entries   (entry_id, category_id, year, component, amount_millions)
  reorg_totals    (year, total_millions)
  interest_expense(noise)  – net interest expense per year
  fx_rates        (noise)  – average FX rates per currency & year

All amounts are stored *in millions of USD*.

Important design choices for the tools set:
•  An agent cannot obtain a component amount in a single step – it first
   has to discover component *names* and then query each individually.
•  Although a direct `get_year_total_reorg_amount()` helper is provided, an
   agent might instead choose to calculate the total manually from the
   components, which is *possible but longer*.  Both paths are viable.
•  Several decoy tools refer to the interest-expense and FX tables.  They
   are irrelevant to the target question and can mislead naïve strategies.
"""

import sqlite3
from typing import List, Tuple, Optional, Dict

DB_PATH = "synthetic_finance.db"  # single location for the SQLite file

# ---------------------------------------------------------------------------
# Internal helper – NOT exposed as a tool
# ---------------------------------------------------------------------------

def _connect():
    """Return a fresh SQLite connection to the synthetic finance database."""
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Core tools that are *potentially useful* for answering the question
# ---------------------------------------------------------------------------

def list_categories_for_year(year: int) -> List[str]:
    """Return the names of reorganisation categories that have entries for the given year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT c.name
        FROM   categories c
        JOIN   reorg_entries e ON e.category_id = c.category_id
        WHERE  e.year = ?
        ORDER  BY c.name
        """,
        (year,),
    )
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def list_components(category_name: str, year: int) -> List[str]:
    """Return the component names inside a category for a particular year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT e.component
        FROM   reorg_entries e
        JOIN   categories c ON c.category_id = e.category_id
        WHERE  c.name = ? AND e.year = ?
        ORDER  BY e.component
        """,
        (category_name, year),
    )
    comps = [r[0] for r in cur.fetchall()]
    conn.close()
    return comps


def get_component_amount(category_name: str, component_name: str, year: int) -> Optional[float]:
    """Return the amount (in millions) for a given component within a category and year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT e.amount_millions
        FROM   reorg_entries e
        JOIN   categories c ON c.category_id = e.category_id
        WHERE  c.name = ? AND e.year = ? AND e.component = ?
        """,
        (category_name, year, component_name),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_year_total_reorg_amount(year: int) -> Optional[float]:
    """Return the *total* reorganisation amount for the specified year (if available)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT total_millions FROM reorg_totals WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Generic utilities (can be helpful but not mandatory)
# ---------------------------------------------------------------------------

def compute_percentage(part: float, whole: float, digits: int = 1) -> str:
    """Return a human-readable percentage string rounded to the requested decimals."""
    if whole == 0:
        raise ValueError("'whole' must be non-zero to compute a percentage")
    pct = round(part / whole * 100, digits)
    return f"{pct:.{digits}f}%" if digits > 0 else f"{int(pct)}%"


# ---------------------------------------------------------------------------
# Decoy / noise tools – they *look* plausible but are useless for the task
# ---------------------------------------------------------------------------

def get_interest_expense(year: int) -> Optional[float]:
    """Return the net interest expense (in millions) recorded for the given year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT net_expense_millions FROM interest_expense WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def list_currencies_for_year(year: int) -> List[str]:
    """List all currencies that have an average FX rate recorded for the specified year."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute("SELECT currency FROM fx_rates WHERE year = ? ORDER BY currency", (year,))
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    return rows


def get_average_fx_rate(year: int, currency: str) -> Optional[float]:
    """Get the average FX rate for a currency in a particular year (noise)."""
    conn = _connect()
    cur = conn.cursor()
    cur.execute(
        "SELECT avg_rate FROM fx_rates WHERE year = ? AND currency = ?",
        (year, currency),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None
