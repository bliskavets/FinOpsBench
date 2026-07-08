"""tools_augmented.py
-------------------------------------------------
High-level, human-oriented tools that expose just enough functionality
on top of the **augmented** synthetic database to let an agent compute

    "What is the percent change of benefits expected to be paid between 2017 and 2018?"

While the core tools are focused on benefit-payment information, a few
extra utilities expose distracting data (stock repurchase, employee
contributions) to increase the action space and make the environment more
challenging.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Database location management
# ---------------------------------------------------------------------------

DB_PATH: Path = Path("synthetic_finance.db")


def set_db_path(path: str | Path):
    """Override the default location of the SQLite database file."""
    global DB_PATH
    DB_PATH = Path(path)


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Make sure the synthetic "
            "database generator has been executed before using the tools."
        )
    # Disable same-thread checks to support async / threaded usage.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# Tools that are useful for the *correct* reasoning chain
# ---------------------------------------------------------------------------

def list_plans_included_in_total() -> List[str]:
    """Return the names of benefit plans that are *included* in the headline total.

    This is a first hop: an agent learns which plans matter when
    calculating the official disclosure number.
    """
    query = "SELECT name FROM plans WHERE include_in_total = 1 ORDER BY name;"
    with _get_conn() as conn:
        rows = conn.execute(query).fetchall()
    return [r[0] for r in rows]


def get_expected_payment_for_plan(year: int, plan_name: str) -> Optional[float]:
    """Return the expected payment (in millions) for *plan_name* in *year*.

    If no record exists, ``None`` is returned.
    """
    sql = (
        "SELECT bp.amount_millions "
        "FROM benefit_payments AS bp "
        "JOIN plans               AS p  ON p.plan_id = bp.plan_id "
        "WHERE bp.year = ? AND p.name = ?;"
    )
    with _get_conn() as conn:
        row = conn.execute(sql, (year, plan_name)).fetchone()
    return None if row is None else float(row[0])


def get_total_expected_benefit_payment(year: int) -> Optional[float]:
    """Return the *total* expected benefit payment (millions) for *year*.

    This call internally sums the payments of all plans that are marked
    as ``include_in_total = 1``.
    """
    sql = (
        "SELECT SUM(bp.amount_millions) "
        "FROM benefit_payments AS bp "
        "JOIN plans               AS p  ON p.plan_id = bp.plan_id "
        "WHERE bp.year = ? AND p.include_in_total = 1;"
    )
    with _get_conn() as conn:
        row = conn.execute(sql, (year,)).fetchone()
    if row is None:
        return None
    return None if row[0] is None else float(row[0])


def calculate_percent_change(start_value: float, end_value: float) -> float:
    """Compute the absolute percent change from *start_value* to *end_value*."""
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percent change")
    return abs((end_value - start_value) / start_value * 100)


# ---------------------------------------------------------------------------
# Distraction / noise tools (plausible but NOT needed to answer)
# ---------------------------------------------------------------------------

def get_stock_repurchase_cost(year: int) -> Optional[float]:
    """Return the cash spent on stock repurchases (in million USD) for *year*."""
    sql = "SELECT cost_million_usd FROM stock_repurchase WHERE year = ?;"
    with _get_conn() as conn:
        row = conn.execute(sql, (year,)).fetchone()
    return None if row is None else float(row[0])


def get_employee_match_contribution(year: int, country: str) -> Optional[float]:
    """Return the company's 401(k)/savings-plan match (millions) for *year*/*country*."""
    sql = """
        SELECT employee_match_million
        FROM employee_contributions
        WHERE year = ? AND country = ?;
    """
    with _get_conn() as conn:
        row = conn.execute(sql, (year, country)).fetchone()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Exported names (tools)
# ---------------------------------------------------------------------------

__all__ = [
    # DB helper
    "set_db_path",
    # Core tools used in correct solution
    "list_plans_included_in_total",
    "get_expected_payment_for_plan",
    "get_total_expected_benefit_payment",
    "calculate_percent_change",
    # Distraction tools
    "get_stock_repurchase_cost",
    "get_employee_match_contribution",
]