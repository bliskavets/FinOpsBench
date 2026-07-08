import sqlite3
from pathlib import Path
from typing import List, Dict, Union

"""
tools_augmented.py
==================
A richer abstraction layer for the *augmented* synthetic database that was
created by `synthetic_db_generator_augmented.py`.

The goals when designing this tool-kit are:
    • keep the path to the correct solution intact (and >1 hop),
    • expose enough granular building blocks so an agent must compose several
      calls, and
    • sprinkle in a few misleading / purely informational helpers that point
      to the non-enforceable (decoy) data.

Periods follow the exact labels stored in the DB:
    "FY2019", "FY2020_2021", "FY2022_2023", "After_2023"
"""

DB_PATH = Path("synthetic_finance.db")
PERIODS = ["FY2019", "FY2020_2021", "FY2022_2023", "After_2023"]

# ---------------------------------------------------------------------------
# Internal helpers  (NOT exposed as public tools)
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: tuple = ()) -> list:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetchone(sql: str, params: tuple = ()):  # pylint: disable=invalid-name
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no rows – bad key?")
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tool functions  (exposed to the agent)
# ---------------------------------------------------------------------------

def list_categories(enforceable_only: bool = False) -> List[str]:
    """Return a list of category names.

    Arguments
    ---------
    enforceable_only : if *True* only categories where `is_enforceable = 1`
                       are returned; otherwise *all* categories are listed.
    """
    if enforceable_only:
        sql = "SELECT name FROM categories WHERE is_enforceable = 1 ORDER BY name"
        return [row[0] for row in _fetchall(sql)]
    sql = "SELECT name FROM categories ORDER BY name"
    return [row[0] for row in _fetchall(sql)]


def get_amount_by_category_and_period(category: str, period: str) -> float:
    """Return the obligation *amount* (in millions USD) for *category* during
    the specified *period*.

    Raises ValueError for unknown category / period combinations.
    """
    if period not in PERIODS:
        raise ValueError(f"Unknown period '{period}'. Allowed values: {PERIODS}")
    sql = (
        "SELECT oa.amount "
        "FROM obligation_amounts oa JOIN categories c ON c.id = oa.category_id "
        "WHERE c.name = ? AND oa.period = ?"
    )
    return _fetchone(sql, (category, period))


def get_total_for_category(category: str) -> float:
    """Return the *total amount across all periods* for a single category.
    Useful if an agent prefers to aggregate by category first and period later.
    """
    sql = (
        "SELECT SUM(oa.amount) "
        "FROM obligation_amounts oa JOIN categories c ON c.id = oa.category_id "
        "WHERE c.name = ?"
    )
    return _fetchone(sql, (category,))


def get_total_enforceable_by_period(period: str) -> float:
    """Aggregate *only enforceable* categories for the given period.
    This is the **core helper** to obtain correct numerator / denominator.
    """
    if period not in PERIODS:
        raise ValueError(f"Unknown period '{period}'. Allowed values: {PERIODS}")
    sql = (
        "SELECT SUM(oa.amount) "
        "FROM obligation_amounts oa "
        "JOIN categories c ON c.id = oa.category_id "
        "WHERE c.is_enforceable = 1 AND oa.period = ?"
    )
    return _fetchone(sql, (period,))


def get_total_unenforceable_by_period(period: str) -> float:
    """Decoy helper – same as above but for NON-enforceable categories.
    Not needed for the correct solution but offered to potentially distract
    poorly designed agents.
    """
    if period not in PERIODS:
        raise ValueError(f"Unknown period '{period}'. Allowed values: {PERIODS}")
    sql = (
        "SELECT SUM(oa.amount) "
        "FROM obligation_amounts oa "
        "JOIN categories c ON c.id = oa.category_id "
        "WHERE c.is_enforceable = 0 AND oa.period = ?"
    )
    return _fetchone(sql, (period,))


def get_period_breakdown_for_category(category: str) -> Dict[str, float]:
    """Return a *dict* mapping each period → amount for the given category.
    Helpful if an agent wants the full picture in a single step.
    """
    breakdown = {}
    for p in PERIODS:
        breakdown[p] = get_amount_by_category_and_period(category, p)
    return breakdown


# Convenience utilities (could save the agent a math step)
# --------------------------------------------------------

def add(values: List[Union[int, float]]) -> float:
    """Return arithmetic sum of an iterable. Pure python helper (no DB access).
    Exists so an agent may chain calls "`add([...])`" rather than replicate
    looping logic.
    """
    return float(sum(values))
