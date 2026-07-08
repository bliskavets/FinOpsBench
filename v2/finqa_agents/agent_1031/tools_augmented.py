"""
A richer set of tools sitting on top of the augmented synthetic_finance.db.
The idea is to force an agent to chain several tool-calls to obtain the two
numbers it ultimately needs:
    • total YoY change in net revenue for 2004
    • final (base + adjustments) impact of the "volume_weather" driver in 2004

The relevant information is deliberately split between different tables, so
we only expose *primitive* accessors; the agent must combine them.

Several distracting tools dealing with operating segments are also provided –
those numbers are **not** required to solve the task but may lure a poorly
reasoning agent into dead-ends.
"""
from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)                                    
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple) -> float | int:
    """Run a query expected to return a single row with a single column."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no result for params " + str(params))
        return row[0]


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Tools actually available to the agent                                      
# ---------------------------------------------------------------------------

def get_fiscal_year_id(year: int) -> int:
    """
    Return the surrogate key (fy_id) representing the given calendar year in
    the fiscal_years table.  Most other tools expect fy_id, not the plain year.
    """
    return int(_fetch_one("SELECT fy_id FROM fiscal_years WHERE year = ?;", (year,)))


def get_net_revenue(year: int) -> float:
    """Return company-wide net revenue (in millions) for the specified year."""
    fy_id = get_fiscal_year_id(year)
    return float(_fetch_one("SELECT net_revenue FROM net_revenue_summary WHERE fy_id = ?;", (fy_id,)))


def year_over_year_net_revenue_change(year: int) -> float:
    """
    Compute the change in net revenue between the given year and the
    immediately preceding year (current – prior).  Result is in millions.
    """
    current = get_net_revenue(year)
    prior = get_net_revenue(year - 1)
    return current - prior


def get_driver_id(driver_name: str) -> int:
    """Return the unique identifier (driver_id) for a given driver name."""
    return int(_fetch_one("SELECT driver_id FROM driver_catalog WHERE driver_name = ?;", (driver_name,)))


def driver_base_impact(year: int, driver_name: str) -> float:
    """
    Fetch the *base* (pre-adjustment) impact of a particular driver on that
    year's net-revenue change.  Value is expressed in millions of dollars.
    """
    fy_id = get_fiscal_year_id(year)
    driver_id = get_driver_id(driver_name)
    return float(
        _fetch_one(
            "SELECT base_amount FROM driver_impacts WHERE fy_id = ? AND driver_id = ?;",
            (fy_id, driver_id),
        )
    )


def driver_adjustments_total(year: int, driver_name: str) -> float:
    """
    Return the *aggregate* of all recorded adjustments for the given driver in
    the specified year.  If no adjustments exist, the function returns 0.0.
    """
    fy_id = get_fiscal_year_id(year)
    driver_id = get_driver_id(driver_name)
    rows = _fetch_all(
        "SELECT COALESCE(SUM(adj_amount), 0.0) FROM driver_adjustments WHERE fy_id = ? AND driver_id = ?;",
        (fy_id, driver_id),
    )
    return float(rows[0][0])


# ------------------------------  DECOYS  -----------------------------------

def list_operating_segments() -> List[str]:
    """Return the names of all operating segments (useful but *not* needed)."""
    rows = _fetch_all("SELECT segment_name FROM operating_segments ORDER BY segment_name;")
    return [r[0] for r in rows]


def segment_net_revenue(year: int, segment_name: str) -> float:
    """
    Net revenue (in millions) for a given operating segment and year.  These
    figures do *not* reconcile to the company total on purpose.
    """
    fy_id = get_fiscal_year_id(year)
    seg_id = _fetch_one("SELECT segment_id FROM operating_segments WHERE segment_name = ?;", (segment_name,))
    return float(
        _fetch_one(
            "SELECT net_revenue FROM segment_net_revenue WHERE segment_id = ? AND fy_id = ?;",
            (seg_id, fy_id),
        )
    )
