"""tools_augmented.py

A richer collection of tools that sit on top of the **augmented** SQLite
schema produced by `synthetic_db_generator_augmented.py`.  The idea is to
expose fairly granular primitives so that an agent must combine several of
them (multi-hop) in order to arrive at the final answer, while also sprinkling
in a few distractions that look plausible but are useless for the current
question.

All tools use the same SQLite database whose path can be overridden through
the `SYNTHETIC_FINANCE_DB` environment variable (defaults to
`synthetic_finance.db`).
"""

import os
import sqlite3
from typing import List, Optional

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Utility helpers (internal – not exported as tools)
###############################################################################

def _connect(db_path: Optional[str] = None):
    path = db_path or DB_PATH
    return sqlite3.connect(path)


def _fetch_one(cur, query: str, params=()):
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("No result returned from DB query.")
    return row[0]

###############################################################################
# Core tools that are (directly or indirectly) useful to solve the task
###############################################################################

def list_regions(db_path: Optional[str] = None) -> List[str]:
    """Return *all* region names present in the database.

    Note that many of these regions are irrelevant to the required
    calculation, so an agent must reason about which ones to keep.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM regions ORDER BY name ASC;")
        return [r[0] for r in cur.fetchall()]
    finally:
        conn.close()


def get_average_advances(region: str, year: int, db_path: Optional[str] = None) -> float:
    """Return *average* short-duration advances (in millions USD) for a region & year.

    Parameters
    ----------
    region : str
        Region name, e.g. "us", "non-us".
    year : int
        Calendar year (2012-2014 in the current dataset).
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT s.avg_advances_mil
            FROM short_duration_advances AS s
              JOIN regions r ON r.id = s.region_id
            WHERE r.name = ? AND s.year = ?;
            """,
            (region, year),
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            raise ValueError(f"No advances data for region '{region}' in {year}.")
        return float(row[0])
    finally:
        conn.close()


def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers."""
    return float(sum(values))


def percentage_change(new_value: float, old_value: float, decimals: int = 1) -> str:
    """Compute percentage change and format with the requested number of decimals.

    Example
    -------
    >>> percentage_change(110, 100)
    '10.0%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from base of 0.")
    pct = (new_value - old_value) / old_value * 100.0
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(round(pct, decimals))

###############################################################################
# Distracting / non-essential tools (may lead an agent astray)
###############################################################################

def get_average_advances_all_regions(year: int, db_path: Optional[str] = None) -> float:
    """Return the *average across every region* (not the total!) for a given year.

    This figure is *not* the one needed for the current question but could be
    mistaken as such by a less careful agent.
    """
    conn = _connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT AVG(avg_advances_mil) FROM short_duration_advances WHERE year = ?;",
            (year,),
        )
        return float(cur.fetchone()[0])
    finally:
        conn.close()


def get_long_term_debt(year: int, db_path: Optional[str] = None) -> float:
    """Return the not-so-relevant long-term debt figure (billions USD)."""
    conn = _connect(db_path)
    try:
        value = _fetch_one(
            conn.cursor(),
            "SELECT amount_bil FROM long_term_debt WHERE year = ?;",
            (year,),
        )
        return float(value)
    finally:
        conn.close()

###############################################################################
# __all__ so that only the intended callables are exposed when using * import
###############################################################################

__all__ = [
    # core tools
    "list_regions",
    "get_average_advances",
    "sum_numbers",
    "percentage_change",
    # distractors
    "get_average_advances_all_regions",
    "get_long_term_debt",
]