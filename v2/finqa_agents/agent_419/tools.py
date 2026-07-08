"""Step 3 – Tool definitions for the synthetic environment

This module exposes a minimal but sufficient set of *abstractions* over the
SQLite database generated in ``synthetic_db_generator.py``.  The functions
here deliberately hide SQL and provide task-oriented helpers that an agent can
compose (in two or more hops) to arrive at the correct answer.

The question we ultimately want to answer is:
    "What were average yearly capital expenditures for Corporate, in millions?"

Available tools
---------------
1. list_capex_for_segment(segment, start_year=None, end_year=None)
     → [(year, amount), ...]
   Returns capital-expenditure figures (in millions) for the requested segment
   and optional year range.

2. get_capex_for_segment_year(segment, year)
     → float
   Convenience wrapper that returns the amount for a single year.

3. average(numbers)
     → float
   Pure utility that computes the arithmetic mean of a list of numerics.  This
   is a separate tool so that the agent must perform at least one extra hop
   after collecting the raw numbers.

All tools are synchronous, side-effect-free and safe to call repeatedly.
"""

from __future__ import annotations

import sqlite3
from statistics import mean
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # default location used by the generator

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _get_connection():
    """Return a *new* SQLite connection to the synthetic database."""
    return sqlite3.connect(_DB_PATH)


def _query_capex(segment: str, start_year: int | None = None, end_year: int | None = None) -> List[Tuple[int, float]]:
    """Low-level query (not exposed as a public tool).

    Parameters
    ----------
    segment : str
        Name of the business segment (case-insensitive match).
    start_year, end_year : int or None
        Inclusive year boundaries.  If either is *None*, that boundary is
        unbounded.
    """
    sql = [
        "SELECT year, amount_millions FROM capital_expenditures WHERE lower(segment) = lower(?)"
    ]
    params: list = [segment]

    if start_year is not None:
        sql.append("AND year >= ?")
        params.append(start_year)
    if end_year is not None:
        sql.append("AND year <= ?")
        params.append(end_year)
    sql.append("ORDER BY year DESC")

    with _get_connection() as conn:
        cur = conn.execute(" " .join(sql), params)
        rows = cur.fetchall()
    return [(int(year), float(amount)) for year, amount in rows]

###############################################################################
# Public tool functions                                                       #
###############################################################################

def list_capex_for_segment(segment: str, start_year: int | None = None, end_year: int | None = None) -> List[Tuple[int, float]]:
    """Return (year, amount) pairs of cap-ex for *segment* within optional range.

    Example
    -------
    >>> list_capex_for_segment("Corporate", 2014, 2015)
    [(2015, 25.0), (2014, 48.0)]
    """
    return _query_capex(segment, start_year, end_year)


def get_capex_for_segment_year(segment: str, year: int) -> float:
    """Return the capital-expenditure amount (in millions) for a single year."""
    records = _query_capex(segment, year, year)
    if not records:
        raise ValueError(f"No capital-expenditure data found for segment '{segment}' in {year}.")
    # exactly one row expected because (segment, year) is the primary key
    return records[0][1]


def average(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Exposed as a standalone tool to make the reasoning path multi-hop.
    """
    if not numbers:
        raise ValueError("Cannot compute average of an empty list of numbers.")
    return mean(numbers)
