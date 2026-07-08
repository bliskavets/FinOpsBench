#!/usr/bin/env python3
"""
tools.py

High-level helper functions ("tools") that an autonomous agent can invoke in
order to gather the information required to answer questions about the
specialty-business financials.  The tools encapsulate all direct database
access so that the agent reasons only in terms of semantically meaningful
operations.

Current database schema (created by `synthetic_db_generator.py`):
-----------------------------------------------------------------
segment_sales(year INTEGER, segment_name TEXT, sales_millions INTEGER)
chemical_sales(year INTEGER, sales_millions INTEGER)

Only the abstractions that are *actually useful* to compute the requested
percentage are provided.  By splitting the retrieval and the calculation into
separate tools we ensure the final solution requires at least a two-hop
trajectory.
"""

import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helper (internal – *not* exposed to the agent)
# ---------------------------------------------------------------------------

def _get_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite file '{DB_PATH}' was not found. Have you run the "
            f"database generator?"
        )
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tool functions (these are the actual tools the agent can call)
# ---------------------------------------------------------------------------

def get_segment_sales_for_year(year: int, segment_name: str) -> Optional[int]:
    """Return sales (in millions of dollars) for the given segment and year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2005).
    segment_name : str
        The business segment name *as stored in the database* (case-insensitive
        match).

    Returns
    -------
    Optional[int]
        Dollar amount (millions).  Returns None if no matching row exists.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT sales_millions
              FROM segment_sales
             WHERE year = ?
               AND LOWER(segment_name) = LOWER(?)
            """,
            (year, segment_name),
        )
        row = cur.fetchone()
        return row[0] if row else None


def get_chemical_sales_for_year(year: int) -> Optional[int]:
    """Return chemicals sales (in millions of dollars) for the specified year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2005).

    Returns
    -------
    Optional[int]
        Dollar amount (millions) or None if not found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT sales_millions FROM chemical_sales WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        return row[0] if row else None


def compute_percentage(part: int, whole: int) -> int:
    """Return `part` as a percentage of `whole`, rounded to the nearest integer.

    Parameters
    ----------
    part : int
        The numerator of the ratio.
    whole : int
        The denominator of the ratio (must be non-zero).

    Returns
    -------
    int
        The rounded percentage value (e.g., 76 for 76%).
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot compute percentage when denominator is zero.")
    return round(part / whole * 100)
