#!/usr/bin/env python3
"""
tools.py

A small toolbox that exposes high-level helper functions for querying the
synthetic SQLite database created by *synthetic_db_generator.py*.

The objective for the agent is to figure out — by combining these tools — the
percentage share that the allowance for **borrowed** funds represents in the
total AFUDC for a particular year.

Only a minimal subset of abstractions that are strictly necessary to accomplish
this task is provided here.  Access to the underlying SQL layer is *not*
exposed: each tool hides the raw database completely and returns plain Python
objects instead.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path("synthetic_finance.db")  # Default location used by generator

# ---------------------------------------------------------------------------
# Low-level internal helper (NOT exposed as a public tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(year: int, metric: str) -> float:
    """Return the AFUDC amount for the given *metric* and *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g., ``2016``)
    metric : str
        Must be one of the two canonical metric identifiers:
            1. ``"allowance_for_borrowed_funds"``
            2. ``"allowance_for_other_funds"``

    Returns
    -------
    float
        Dollar amount stored in the database for the (metric, year) pair.
    """
    if metric not in {"allowance_for_borrowed_funds", "allowance_for_other_funds"}:
        raise ValueError(f"Unsupported metric name: {metric!r}")

    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The database file 'synthetic_finance.db' was not found in the current directory. "
            "Make sure to run synthetic_db_generator.py first."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   afudc_data
            WHERE  year = ? AND metric = ?
            """,
            (year, metric),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"No data found for year={year}, metric={metric}")
        return float(row[0])

# ---------------------------------------------------------------------------
# PUBLIC TOOLS (visible to the agent)
# ---------------------------------------------------------------------------

def get_borrowed_funds_allowance(year: int) -> float:
    """Retrieve the *allowance for borrowed funds used during construction* for a given year.

    Example
    -------
    >>> get_borrowed_funds_allowance(2016)
    6.0
    """
    return _fetch_single_value(year, "allowance_for_borrowed_funds")


def get_other_funds_allowance(year: int) -> float:
    """Retrieve the *allowance for other funds used during construction* for a given year.

    Example
    -------
    >>> get_other_funds_allowance(2016)
    15.0
    """
    return _fetch_single_value(year, "allowance_for_other_funds")


def list_available_years() -> List[int]:
    """Return a sorted list of the distinct years that appear in the AFUDC table."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The database file 'synthetic_finance.db' was not found in the current directory. "
            "Make sure to run synthetic_db_generator.py first."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM afudc_data ORDER BY year;")
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]


# A simple registry that can be consumed automatically by smol-agents
__all__ = [
    "get_borrowed_funds_allowance",
    "get_other_funds_allowance",
    "list_available_years",
]
