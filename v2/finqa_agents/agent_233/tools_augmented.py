"""tools_augmented.py
======================
A richer toolset that sits on top of the *augmented* synthetic finance
SQLite database generated via *synthetic_db_generator_augmented.py*.

Only a subset of the tools are strictly necessary to answer the target
question, but several extra ones are exposed in order to make the search
space larger and therefore the environment more challenging for an agent.

Design goals
------------
1. Preserve functional abstraction – no direct SQL access for the agent.
2. Make the correct path require **multiple hops** (≥ 2 calls):
     • fetch Q4 obligation for 2008
     • fetch Q4 obligation for 2009
     • compute percentage increase
     • optionally format result
3. Inject plausible but irrelevant alternatives so that a naïve agent may
   wander (e.g. adjustments, revenue growth, absolute-difference helper).
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (not meant to be called by the agent directly)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple, db_path: str = DEFAULT_DB_PATH) -> Optional[float]:
    """Run a query that is expected to return a single numeric cell."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


def _fetch_column(query: str, params: tuple, db_path: str = DEFAULT_DB_PATH) -> List[float]:
    """Return a whole column from the result set as list[float]."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return [float(r[0]) for r in rows]

# ---------------------------------------------------------------------------
# Core tools needed for the *correct* reasoning path
# ---------------------------------------------------------------------------

def get_quarterly_obligation(year: int, quarter: str, db_path: str = DEFAULT_DB_PATH) -> float:
    """Return Marathon Oil's asset-retirement obligation *in millions USD*
    at the **end of the specified quarter**.

    Parameters
    ----------
    year : int
        Calendar year, e.g. 2009.
    quarter : str
        'Q1', 'Q2', 'Q3' or 'Q4' (capitalised).
    db_path : str, optional
        Location of the SQLite file to query.
    """
    if quarter not in {"Q1", "Q2", "Q3", "Q4"}:
        raise ValueError("quarter must be one of 'Q1', 'Q2', 'Q3', 'Q4'.")
    value = _fetch_single_value(
        "SELECT obligation_million FROM obligations_quarterly WHERE year = ? AND quarter = ?;",
        (year, quarter),
        db_path,
    )
    if value is None:
        raise ValueError(f"No obligation data found for {year} {quarter}.")
    return value


def compute_percentage_increase(new_value: float, old_value: float) -> float:
    """Compute percentage increase from *old_value* to *new_value*."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    return ((new_value - old_value) / old_value) * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a float as a percentage string with the given decimals."""
    pattern = f"{{:.{decimals}f}}%"
    return pattern.format(value)

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def sum_obligation_adjustments(year: int, db_path: str = DEFAULT_DB_PATH) -> float:
    """Return the *net* obligation adjustments recorded for the given year.
    (Irrelevant for the main answer but useful noise.)"""
    total = _fetch_single_value(
        "SELECT COALESCE(SUM(amount_million), 0) FROM obligations_adjustments WHERE year = ?;",
        (year,),
        db_path,
    )
    return 0.0 if total is None else total


def get_total_annual_revenue(year: int, db_path: str = DEFAULT_DB_PATH) -> float:
    """Return company revenue (in millions) for the specified year."""
    rev = _fetch_single_value(
        "SELECT revenue_million FROM company_revenue WHERE year = ?;",
        (year,),
        db_path,
    )
    if rev is None:
        raise ValueError(f"No revenue data found for year {year}.")
    return rev


def compute_absolute_difference(a: float, b: float) -> float:
    """Absolute numerical gap between *a* and *b* (distractor helper)."""
    return abs(a - b)


def list_available_quarters(year: int, db_path: str = DEFAULT_DB_PATH) -> List[str]:
    """Return a list of quarters for which obligation data exists (helper)."""
    quarters = _fetch_column(
        "SELECT quarter FROM obligations_quarterly WHERE year = ? ORDER BY quarter;",
        (year,),
        db_path,
    )
    return [str(q) for q in quarters]
