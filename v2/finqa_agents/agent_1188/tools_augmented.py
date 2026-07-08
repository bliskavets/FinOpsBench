"""tools_augmented.py
A richer set of tools built on top of the *augmented* synthetic_finance.db
produced by `synthetic_db_generator_augmented.py`.

The goal of this toolkit is two–fold:
1. Expose the minimum abstractions required to compute percentage growth of
   an index between two years (in our use-case, the S&P 500 between 2011 and
   2016).
2. Provide **additional** utilities that look useful but are, in fact,
   irrelevant to that narrow task.  These act as decoys and increase the
   branching factor of the search space for an autonomous agent.

All functions raise `ValueError` on missing data to help agents detect
mistakes early.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from statistics import mean
from typing import List, Tuple, Dict, Any

_DB_PATH = "synthetic_finance.db"  # default file name used by the DB generator


# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    """Return a cached sqlite3 connection object."""
    # We purposefully keep the connection open/cached for the entire runtime
    # to avoid repeated disk I/O when the agent calls multiple tools.
    if not hasattr(_get_conn, "_conn"):
        _get_conn._conn = sqlite3.connect(_DB_PATH)
    return _get_conn._conn


def _query_one(sql: str, params: Tuple[Any, ...]) -> Any:
    cur = _get_conn().execute(sql, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("No data found for query: %s | %s" % (sql, params))
    return row[0]


def _query_all(sql: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    cur = _get_conn().execute(sql, params)
    rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Essential tools for the task
# ---------------------------------------------------------------------------

@lru_cache(maxsize=None)
def get_index_id_by_name(index_name: str) -> int:
    """Return the internal numeric `index_id` that corresponds to *index_name*.

    Example
    -------
    >>> get_index_id_by_name("S&P 500")
    1
    """
    sql = "SELECT index_id FROM index_meta WHERE lower(index_name) = lower(?)"
    return int(_query_one(sql, (index_name,)))


@lru_cache(maxsize=None)
def get_annual_closing_value(index_id: int, year: int) -> float:
    """Fetch the *rebased* closing value for a given index and calendar year."""
    sql = (
        "SELECT closing_value FROM index_annual_returns "
        "WHERE index_id = ? AND year = ?"
    )
    return float(_query_one(sql, (index_id, year)))


def calculate_percentage_change(start_value: float, end_value: float) -> float:
    """Calculate the % change from *start_value* to *end_value*.

    Formula: ((end / start) - 1) * 100
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero")
    return ((end_value / start_value) - 1) * 100.0


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format *value* as a percentage string rounded to *decimals* places."""
    return f"{round(value, decimals):.{decimals}f}%"

# ---------------------------------------------------------------------------
# Supplementary / decoy tools (increase search surface)
# ---------------------------------------------------------------------------

def list_all_indices() -> List[str]:
    """Return the names of every index contained in the database."""
    rows = _query_all("SELECT index_name FROM index_meta ORDER BY index_name;")
    return [r[0] for r in rows]


def get_dividend_yield(index_name: str, year: int) -> float:
    """Return the (mostly irrelevant) dividend yield for an index & year."""
    idx_id = get_index_id_by_name(index_name)
    sql = (
        "SELECT dividend_yield FROM index_annual_returns "
        "WHERE index_id = ? AND year = ?"
    )
    return float(_query_one(sql, (idx_id, year)))


def average_monthly_value(index_name: str, year: int) -> float:
    """Compute the average of the 12 monthly values for *index_name* in *year*.
    This is a red-herring metric, *not* needed to compute the multi-year
    growth rate.
    """
    idx_id = get_index_id_by_name(index_name)
    sql = (
        "SELECT value FROM index_monthly_values "
        "WHERE index_id = ? AND year = ?"
    )
    values = [row[0] for row in _query_all(sql, (idx_id, year))]
    if not values:
        raise ValueError(f"No monthly data for {index_name} in {year}")
    return round(mean(values), 2)


def compare_total_return(index_name_a: str, index_name_b: str, year: int) -> str:
    """Another distraction: compare total return of two indices for a year."""
    idx_a, idx_b = get_index_id_by_name(index_name_a), get_index_id_by_name(index_name_b)
    sql = (
        "SELECT total_return FROM index_annual_returns WHERE index_id = ? AND year = ?"
    )
    tr_a = float(_query_one(sql, (idx_a, year)))
    tr_b = float(_query_one(sql, (idx_b, year)))
    if tr_a > tr_b:
        return f"{index_name_a} outperformed {index_name_b} in {year}."
    elif tr_b > tr_a:
        return f"{index_name_b} outperformed {index_name_a} in {year}."
    else:
        return f"{index_name_a} and {index_name_b} had identical performance in {year}."