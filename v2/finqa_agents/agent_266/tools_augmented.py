"""tools_augmented.py
=================================
High-level, human-readable helper functions that expose just enough
information to allow an agent to derive the answer, while hiding the raw
SQL layer.  They are designed for the *augmented* database that contains
multiple inter-related tables and a fair amount of noisy / irrelevant
information.

Design goals
------------
1. Force the agent to take **at least two hops**:
   • First resolve the canonical year (e.g. 2013) ➜ internal year_id
   • Then obtain both the fuel expense and the percentage share using that
     opaque year_id.
   • Finally compute the total operating expense.
2. Supply a few extra tools that look plausible but are **useless** for the
   current question (red-herrings).

All numeric amounts are expressed in *millions USD* unless otherwise
stated.
"""
from __future__ import annotations
import sqlite3
from typing import List, Dict, Any, Tuple

DB_PATH = "synthetic_finance.db"  # assumed to be created already by the augmented generator

###########################
# Internal utility helpers
###########################

def _fetchall(query: str, params: Tuple[Any, ...] = ()) -> List[tuple]:
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: Tuple[Any, ...] = ()) -> Any:
    rows = _fetchall(query, params)
    if not rows:
        raise ValueError("Query returned no rows – please verify your parameters.")
    if len(rows[0]) != 1:
        raise ValueError("Expected a single column in result set.")
    return rows[0][0]

####################
# Public tool APIs
####################

def list_canonical_years() -> List[int]:
    """Return all canonical_year values present in the `years` table.  Example:
    [2010, 2011, 2012, 2013, 2014, 2015]
    """
    rows = _fetchall("SELECT DISTINCT canonical_year FROM years ORDER BY canonical_year;")
    return [r[0] for r in rows]


def resolve_year_id(canonical_year: int) -> str:
    """Translate a *canonical* year (e.g. 2013) into the internal `year_id` string
    used across other tables (e.g. '2013 ( a )').
    Raises if there is no unique mapping.
    """
    rows = _fetchall("SELECT id FROM years WHERE canonical_year = ?;", (canonical_year,))
    if len(rows) != 1:
        raise ValueError(f"Expected exactly one year_id for canonical_year={canonical_year}, got {len(rows)}.")
    return rows[0][0]


def list_expense_categories(year_id: str) -> List[str]:
    """List all expense categories tracked for a given year_id."""
    rows = _fetchall(
        "SELECT category FROM expense_category_shares WHERE year_id = ? ORDER BY category;",
        (year_id,),
    )
    return [r[0] for r in rows]


def get_category_percentage(year_id: str, category: str) -> float:
    """Return the percentage share (e.g. 35.4) that `category` represents of total
    operating expenses for the provided year_id.
    """
    pct = _fetchone(
        "SELECT pct FROM expense_category_shares WHERE year_id = ? AND category = ?;",
        (year_id, category),
    )
    return float(pct)


def get_fuel_expense(year_id: str) -> float:
    """Return the aircraft fuel expense (in millions USD) for the given year_id."""
    expense = _fetchone(
        "SELECT fuel_expense FROM fuel_costs WHERE year_id = ?;",
        (year_id,),
    )
    return float(expense)


def compute_total_operating_expenses(cost: float, pct_share: float) -> int:
    """Utility to compute total operating expenses when a cost figure and its
    percentage share are known.  Result is rounded to nearest integer.
    (cost / (pct_share / 100))
    """
    if pct_share == 0:
        raise ValueError("Percentage share cannot be zero.")
    return int(round(cost / (pct_share / 100.0)))

###############################
# Extra / decoy helper tools  #
###############################

def get_misc_operational_metrics(year_id: str) -> Dict[str, float]:
    """Return a mapping of miscellaneous operational metric names ➜ values.  *Not*
    needed for the current financial question but looks tempting.
    """
    rows = _fetchall(
        "SELECT metric_name, metric_value FROM misc_operational_metrics WHERE year_id = ?;",
        (year_id,),
    )
    return {name: value for name, value in rows}


def get_average_fuel_price(year_id: str) -> float:
    """Return average jet-fuel price per gallon for the given year.  This number
    is *irrelevant* for computing total operating expenses but could distract
    an unwary agent.
    """
    price = _fetchone(
        "SELECT avg_price FROM fuel_costs WHERE year_id = ?;",
        (year_id,),
    )
    return float(price)
