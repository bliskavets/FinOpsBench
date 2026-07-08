"""tools.py
-----------
A minimal collection of *task-oriented* helper functions ("tools") an agent
can invoke in order to compute the answer:
    What was the average aeronautics 2019 operating profit from 2013 to 2015?

We deliberately expose *small, composable* abstractions so that solving the
problem requires more than one hop:

1. `get_available_years()`            – discover which financial years exist.
2. `get_operating_profit(year)`       – fetch the operating-profit figure for a
                                        concrete year.
3. `calculate_average(numbers)`       – do the arithmetic once the numbers are
                                        collected.

Internally the tools talk to the SQLite database created by
`synthetic_db_generator.py`.  They never expose raw SQL to the agent – they
only return the precise information advertised.
"""

from __future__ import annotations

import contextlib
import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path("synthetic_finance.db")  # default name used by generator

# ---------------------------------------------------------------------------
# Helper – internal only
# ---------------------------------------------------------------------------

def _connect():
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found at {_DB_PATH.resolve()}. Did you run the "
            "synthetic_db_generator script first?"
        )
    return sqlite3.connect(_DB_PATH)

# ---------------------------------------------------------------------------
# Public tools (these are the functions the agent will be allowed to call)
# ---------------------------------------------------------------------------

def get_available_years() -> List[int]:
    """Return a sorted list of financial years for which we have data."""
    with contextlib.closing(_connect()) as conn, conn as cur:
        rows = cur.execute("SELECT year FROM aeronautics_financials").fetchall()
    return sorted(row[0] for row in rows)


def get_operating_profit(year: int) -> float:
    """Return the operating-profit (in millions USD) for the given *year*.

    Raises
    ------
    ValueError
        If the year is not present in the database.
    """
    with contextlib.closing(_connect()) as conn, conn as cur:
        row = cur.execute(
            "SELECT operating_profit FROM aeronautics_financials WHERE year = ?",
            (year,),
        ).fetchone()
    if row is None:
        raise ValueError(f"No operating-profit information for year {year}.")
    return float(row[0])


def calculate_average(numbers: List[float]) -> float:
    """Return the arithmetic mean of *numbers* rounded to one decimal place."""
    if not numbers:
        raise ValueError("`numbers` must contain at least one element.")
    avg = sum(numbers) / len(numbers)
    # The reference answer is given to one decimal place, so we replicate that.
    return round(avg, 1)


# A neat export list so tooling libraries can discover what is callable.
__all__ = [
    "get_available_years",
    "get_operating_profit",
    "calculate_average",
]