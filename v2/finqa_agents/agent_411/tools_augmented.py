"""Toolset (augmented version)

These are the abstractions that an agent can invoke to retrieve information
from the *augmented* synthetic database produced in step-5.  Direct SQL access
is **not** exposed; instead, narrowly-scoped helper functions are provided.
Some of the tools are mission-critical for solving the target task, while
others serve as plausible distractions.
"""

import sqlite3
from typing import List, Dict, Tuple, Optional
from functools import lru_cache

_DB_PATH = "synthetic_finance.db"  # expected location of the DB created earlier

###############################################################################
# Internal utilities (NOT exposed)                                            #
###############################################################################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetch_one(query: str, params: Tuple = ()) -> Tuple:
    rows = _fetch_all(query, params)
    if not rows:
        raise ValueError("Query returned no rows – please verify your inputs.")
    return rows[0]

###############################################################################
# Core tools that could be useful                                             #
###############################################################################

def list_espp_program_names() -> List[str]:
    """Return the names of every stock-purchase programme in the database."""
    rows = _fetch_all("SELECT program_name FROM espp_programs ORDER BY program_id;")
    return [r[0] for r in rows]


def get_program_id(program_name: str) -> int:
    """Translate a programme name into its integer identifier."""
    row = _fetch_one(
        "SELECT program_id FROM espp_programs WHERE program_name = ?;", (program_name,)
    )
    return row[0]


def list_years_with_data(program_id: int, start_year: Optional[int] = None, end_year: Optional[int] = None) -> List[int]:
    """List every fiscal year for which *both* share count *and* price data exist.

    Optional start/end bounds can be provided to narrow the time window.
    """
    q = (
        "SELECT year FROM espp_issuances WHERE program_id = ? "
        "INTERSECT SELECT year FROM espp_prices WHERE program_id = ? "
        "ORDER BY year;"
    )
    years = [r[0] for r in _fetch_all(q, (program_id, program_id))]
    if start_year is not None:
        years = [y for y in years if y >= start_year]
    if end_year is not None:
        years = [y for y in years if y <= end_year]
    return years


def get_shares_issued(program_id: int, year: int) -> int:
    """Return the number of shares issued for a given programme/year."""
    row = _fetch_one(
        "SELECT shares_issued FROM espp_issuances WHERE program_id = ? AND year = ?;",
        (program_id, year),
    )
    return row[0]


def get_weighted_avg_price(program_id: int, year: int) -> float:
    """Return the weighted-average issuance price for a given programme/year."""
    row = _fetch_one(
        "SELECT weighted_avg_price FROM espp_prices WHERE program_id = ? AND year = ?;",
        (program_id, year),
    )
    return row[0]


def calculate_dollar_value(shares: int, price: float) -> float:
    """Utility to multiply *shares* × *price* (rounded to 2 decimals)."""
    return round(shares * price, 2)


def aggregate_values(values: List[float]) -> float:
    """Sum a list of monetary values and round the result to 2 decimals."""
    return round(sum(values), 2)

###############################################################################
# Supplemental / potentially distracting tools                               #
###############################################################################

def get_dividend_for_year(year: int) -> float:
    """Return the cash dividend per share for *year* (not relevant to ESPP)."""
    row = _fetch_one("SELECT dividend FROM dividend_history WHERE year = ?;", (year,))
    return row[0]


def list_stock_splits() -> List[Dict[str, str]]:
    """Return every stock-split event on record (pure distraction)."""
    rows = _fetch_all("SELECT split_date, split_ratio, description FROM stock_splits;")
    return [
        {"date": r[0], "ratio": r[1], "description": r[2]}  # type: ignore[index]
        for r in rows
    ]

###############################################################################
# Re-export what should be visible to an agent                                #
###############################################################################

__all__ = [
    "list_espp_program_names",
    "get_program_id",
    "list_years_with_data",
    "get_shares_issued",
    "get_weighted_avg_price",
    "calculate_dollar_value",
    "aggregate_values",
    # Distraction helpers
    "get_dividend_for_year",
    "list_stock_splits",
]