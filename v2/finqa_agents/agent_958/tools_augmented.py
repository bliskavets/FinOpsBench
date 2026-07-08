"""
tools_augmented.py
------------------
High-level helper functions ("tools") built on top of the *augmented* synthetic
finance database produced by `synthetic_db_generator_augmented.py`.

The goal is to expose a rich but *safe* interface for language-model agents so
they can retrieve information without issuing raw SQL.  Functions are purposely
kept small and narrowly-scoped so that answering even a simple query typically
requires chaining several tool calls together.

Only a subset of these tools are actually required to answer the target
question (the 5-year return of the S&P Financial Index), but additional tools
are included to create a noisier action space and to make shallow exploration
strategies less effective.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List

# Absolute path to the database that both the environment builder and agents
# will reference.  The file is generated at runtime by the provided generator
# scripts.
_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################################
# Helper utilities (NOT exported)                                             #
###############################################################################

def _fetchone(query: str, params: tuple):
    """Internal helper that executes a query expected to return a single row."""
    with sqlite3.connect(str(_DB_PATH)) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the given parameters.")
        return row[0]


def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a query and return *all* rows."""
    with sqlite3.connect(str(_DB_PATH)) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools                                                                #
###############################################################################

# ---------------------------------------------------------------------------
# Core, task-relevant tools                                                   
# ---------------------------------------------------------------------------

def list_all_indices() -> List[str]:
    """Return a list of *all* index names present in the database."""
    rows = _fetchall("SELECT name FROM indices ORDER BY name", ())
    return [r[0] for r in rows]


def get_index_id(index_name: str) -> int:
    """Translate a human-readable index name to its internal integer ID."""
    q = "SELECT id FROM indices WHERE name = ?"
    return int(_fetchone(q, (index_name.lower(),)))


def get_year_end_value(index_id: int, year: int) -> float:
    """Return the 31-Dec closing value for the given index and year.

    Parameters
    ----------
    index_id : int
        Primary-key identifier from the `indices` table.
    year : int
        Calendar year (e.g. 2015).
    """
    date_str = f"{year}-12-31"
    q = "SELECT value FROM index_yearly_values WHERE index_id = ? AND date = ?"
    return float(_fetchone(q, (index_id, date_str)))


def get_available_years_for_index(index_id: int) -> List[int]:
    """Return a sorted list of years for which we have data for the index."""
    q = "SELECT substr(date, 1, 4) AS yr FROM index_yearly_values WHERE index_id = ? ORDER BY yr"
    rows = _fetchall(q, (index_id,))
    return sorted({int(r[0]) for r in rows})


def get_yearly_values_between(index_id: int, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping {year: price} for the inclusive range [start_year, end_year]."""
    q = (
        "SELECT substr(date,1,4) AS yr, value "
        "FROM index_yearly_values "
        "WHERE index_id = ? AND yr BETWEEN ? AND ?"
    )
    rows = _fetchall(q, (index_id, str(start_year), str(end_year)))
    return {int(year): float(val) for year, val in rows}


def percentage_return(initial_value: float, final_value: float) -> str:
    """Compute percentage return formatted to two decimals with a % sign."""
    if initial_value == 0:
        raise ValueError("Initial value cannot be zero when computing return.")
    pct = (final_value - initial_value) / initial_value * 100
    return f"{pct:.2f}%"

# ---------------------------------------------------------------------------
# Distraction / decoy tools (not required for the correct answer)            #
# ---------------------------------------------------------------------------

def get_average_dividend(index_name: str, start_year: int, end_year: int) -> float:
    """Return the mean dividend for an index across a year range.
    Intended as a plausible but irrelevant distraction.
    """
    idx_id = get_index_id(index_name)
    q = (
        "SELECT AVG(dividend) FROM index_dividends "
        "WHERE index_id = ? AND substr(date,1,4) BETWEEN ? AND ?"
    )
    return float(_fetchone(q, (idx_id, str(start_year), str(end_year))))


def get_macro_indicator(indicator_name: str, year: int) -> float:
    """Return a macro-economic indicator value (completely irrelevant)."""
    q = "SELECT value FROM macro_indicators WHERE indicator_name = ? AND year = ?"
    return float(_fetchone(q, (indicator_name.lower(), year)))

__all__ = [
    # Core tools
    "list_all_indices",
    "get_index_id",
    "get_year_end_value",
    "get_available_years_for_index",
    "get_yearly_values_between",
    "percentage_return",
    # Noise tools
    "get_average_dividend",
    "get_macro_indicator",
]
