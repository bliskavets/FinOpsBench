"""
Tools – Augmented version
=========================
High-level, human-readable helpers that sit **on top** of the _augmented_ SQLite
schema built by `synthetic_db_generator_augmented.py`.

The goal is to expose just enough functionality for an LLM agent to retrieve the
numbers needed to answer questions such as the 2010 share of trading days with
firm-wide gains above $210 million, while also providing several auxiliary /
irrelevant tools that may act as distractions.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

###############################################################################
# Constants
###############################################################################

# The canonical DB path lives next to this file (created by the generator).
DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###############################################################################
# Internal helpers – NOT exposed to the agent
###############################################################################

def _fetch_one(query: str, params: tuple = ()):
    """Return the first column from the first row (or *None*)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Return *all* rows for *query* with *params*."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Core tools likely relevant to the correct plan
###############################################################################

def get_total_trading_days(year: int) -> int:
    """Return the number of trading days that appear in the database for *year*."""
    q = "SELECT COUNT(*) FROM trading_days WHERE year = ?"
    return int(_fetch_one(q, (year,)))


def get_trading_date_ids(year: int) -> List[int]:
    """Return a list of surrogate *date_id* values for all trading days in *year*.
    The list is ordered chronologically (ascending by original date)."""
    q = "SELECT date_id FROM trading_days WHERE year = ? ORDER BY trading_date"
    rows = _fetch_all(q, (year,))
    return [r[0] for r in rows]


def get_divisions() -> List[str]:
    """Return the distinct list of division labels present in the DB."""
    q = "SELECT DISTINCT division FROM division_results ORDER BY division"
    rows = _fetch_all(q)
    return [r[0] for r in rows]


def get_division_gain(date_id: int, division: str) -> float:
    """Return the P&L (USD millions) for *division* on the given *date_id*."""
    q = (
        "SELECT gain_loss_mil FROM division_results "
        "WHERE date_id = ? AND division = ?"
    )
    return float(_fetch_one(q, (date_id, division)))


def get_firm_gain_for_date(date_id: int) -> float:
    """Return the *firm-wide* gain / loss (sum of all divisions) for *date_id*."""
    q = "SELECT SUM(gain_loss_mil) FROM division_results WHERE date_id = ?"
    return float(_fetch_one(q, (date_id,)))


def get_days_with_firm_gain_above(year: int, threshold_mil: float) -> int:
    """Return how many trading days in *year* had *firm-wide* gain strictly above
    *threshold_mil* (USD millions).
    Internally this performs the aggregation inside SQLite for efficiency so
    the agent does not have to iterate day-by-day – but an agent *could* reach
    the same result via `get_trading_date_ids()` + `get_firm_gain_for_date()`.
    """
    q = (
        "SELECT COUNT(*) FROM ("
        "  SELECT td.date_id, SUM(dr.gain_loss_mil) AS firm_gain "
        "  FROM trading_days td "
        "  JOIN division_results dr ON td.date_id = dr.date_id "
        "  WHERE td.year = ? "
        "  GROUP BY td.date_id "
        "  HAVING firm_gain > ?"
        ") sub"
    )
    return int(_fetch_one(q, (year, threshold_mil)))


def list_firm_gains(year: int) -> List[float]:
    """Return a chronological list of *firm-wide* daily P&L (USD millions) for
    the requested *year*.  Mainly useful for exploration / debugging."""
    q = (
        "SELECT SUM(dr.gain_loss_mil) AS firm_gain "
        "FROM trading_days td "
        "JOIN division_results dr ON td.date_id = dr.date_id "
        "WHERE td.year = ? "
        "GROUP BY td.date_id "
        "ORDER BY td.trading_date"
    )
    rows = _fetch_all(q, (year,))
    return [float(r[0]) for r in rows]

###############################################################################
# Generic math helpers (shared with the base tools, re-implemented here so the
# agent does not need to import two different modules)
###############################################################################

def calculate_percentage(part: int | float, whole: int | float, decimals: int = 1) -> float:
    """Return `part / whole * 100` rounded to *decimals* places."""
    if whole == 0:
        raise ValueError("'whole' cannot be zero while computing percentage")
    return round(part / whole * 100.0, decimals)

###############################################################################
# Additional / distracting helpers (not required for the target answer)
###############################################################################

def get_average_gain_for_division(year: int, division: str) -> float:
    """Return the *average* daily P&L for *division* during *year*.  (Not needed
    for the current task but included for completeness.)"""
    q = (
        "SELECT AVG(gain_loss_mil) FROM division_results dr "
        "JOIN trading_days td ON dr.date_id = td.date_id "
        "WHERE td.year = ? AND dr.division = ?"
    )
    return float(_fetch_one(q, (year, division)))


def list_division_gains(year: int, division: str) -> List[float]:
    """Return a chronological list of daily P&L for *division* in *year*."""
    q = (
        "SELECT dr.gain_loss_mil "
        "FROM division_results dr "
        "JOIN trading_days td ON dr.date_id = td.date_id "
        "WHERE td.year = ? AND dr.division = ? "
        "ORDER BY td.trading_date"
    )
    rows = _fetch_all(q, (year, division))
    return [float(r[0]) for r in rows]
