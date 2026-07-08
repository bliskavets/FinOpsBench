"""tools_augmented.py

Augmented tool set built on top of the *augmented* synthetic_finance.db that is
produced by synthetic_db_generator_augmented.py.

The high-level design goal is to expose several overlapping ways to retrieve
(or construct) the key number – *total long-term debt net of unamortized
discounts* – while simultaneously providing extra paths that are irrelevant or
only partially useful.  An agent must pick a coherent sequence of tools to
arrive at the correct answer.

All monetary amounts are expressed in millions of U.S. dollars, matching the
figures stored in the database.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Dict, List, Optional, Tuple

_DB_FILENAME = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exported)
# ---------------------------------------------------------------------------

def _connect(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Return a read-only SQLite connection to *db_path* (default: _DB_FILENAME)."""
    path = db_path or _DB_FILENAME
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"SQLite database '{path}' was not found. Did you run the generator?"
        )
    uri = f"file:{os.path.abspath(path)}?immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def list_available_years(db_path: Optional[str] = None) -> List[int]:
    """Return a sorted list of fiscal years for which *any* long-term-debt data
    exists.  Helpful for discovery but not strictly necessary.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM long_term_debt_gross ORDER BY year;")
        return [row[0] for row in cur.fetchall()]


def get_gross_long_term_debt(year: int, db_path: Optional[str] = None) -> float:
    """Return the *gross* long-term debt that appears on the balance sheet for
    the specified year (no discounts or current maturities removed)."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM long_term_debt_gross WHERE year = ?;", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Year {year} not found in long_term_debt_gross table")
        return float(row[0])


def list_debt_adjustments(year: int, db_path: Optional[str] = None) -> Dict[str, float]:
    """Return a mapping *{adjustment_type: amount}* for all debt adjustments that
    were recorded in the given year.  Examples of *adjustment_type* include
    'unamortized_discount' and 'current_maturities'."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT type, amount FROM debt_adjustments WHERE year = ?;", (year,)
        )
        rows = cur.fetchall()
        if not rows:
            raise KeyError(f"No debt_adjustments found for year {year}")
        return {t: float(a) for t, a in rows}


def get_debt_adjustment(year: int, adjustment_type: str, db_path: Optional[str] = None) -> float:
    """Return a single adjustment *amount* for the given year and *adjustment_type*.
    The function raises KeyError if that combination does not exist."""
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount FROM debt_adjustments WHERE year = ? AND type = ?;",
            (year, adjustment_type),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"Adjustment type '{adjustment_type}' not found for year {year}"
            )
        return float(row[0])


def get_derived_metric(year: int, metric_name: str, db_path: Optional[str] = None) -> float:
    """Fetch a pre-calculated derived *value* for the specified (*year*,
    *metric_name*) pair.  E.g. `metric_name = 'lt_debt_net_of_discounts'`.
    This provides a *shortcut* path – however, an agent must still discover
    which metric is relevant and then apply further calculations for the final
    answer.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM derived_metrics WHERE year = ? AND metric = ?;",
            (year, metric_name),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Metric '{metric_name}' not found for year {year}")
        return float(row[0])


def calculate_percent_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* → *new_value* using the
    standard formula `(new − old) / old × 100`.  A negative result indicates a
    decrease.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percent change")
    return (new_value - old_value) / old_value * 100.0

# ---------------------------------------------------------------------------
# Distraction / red-herring tools (still exported – up to the agent to ignore)
# ---------------------------------------------------------------------------

def get_distraction_financial(year: int, line_item: str, db_path: Optional[str] = None) -> float:
    """Return the *value* of an arbitrary line item stored in the
    `distraction_financials` table.  The data returned by this function is **not
    useful** for solving the main question – it exists to increase the search
    space.
    """
    with _connect(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM distraction_financials WHERE year = ? AND line_item = ?;",
            (year, line_item),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"Line item '{line_item}' not found for year {year} in distraction_financials"
            )
        return float(row[0])


# ---------------------------------------------------------------------------
# Helper for net long-term debt (multi-hop friendly)
# ---------------------------------------------------------------------------

def compute_net_long_term_debt(year: int, db_path: Optional[str] = None) -> float:
    """Compute *long-term debt net of unamortized discounts* on the fly by:
        net = gross + adjustment('unamortized_discount')
    This mirrors the metric present in the `derived_metrics` table but forces an
    agent (or the caller) to pull together information from two tables, thereby
    enabling a longer reasoning chain.
    """
    gross = get_gross_long_term_debt(year, db_path)
    discount = get_debt_adjustment(year, "unamortized_discount", db_path)
    return gross + discount


__all__ = [
    # Discovery helpers
    "list_available_years",
    # Core debt-related tools
    "get_gross_long_term_debt",
    "list_debt_adjustments",
    "get_debt_adjustment",
    "get_derived_metric",
    "compute_net_long_term_debt",
    # Calculation utility
    "calculate_percent_change",
    # Distraction tools
    "get_distraction_financial",
]