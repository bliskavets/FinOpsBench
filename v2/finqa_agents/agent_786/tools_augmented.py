"""tools_augmented.py

A richer – and deliberately more granular – toolset that sits on top of the
augmented SQLite database produced by `synthetic_db_generator_augmented.py`.
None of the tools exposes raw SQL; instead they present narrowly-scoped,
human-readable functions that can be chained by an LLM-style agent.

The real information needed to solve the task (net revenue for 2016 and 2017)
is accessible, but never in a single call – the agent has to:
  1. Discover the correct metric name (e.g. via `list_metric_names`).
  2. Map that name to an internal `metric_id` (`get_metric_id`).
  3. Find the calendar years available for that metric 
     (`list_years_for_metric`).
  4. Convert each calendar year to the surrogate `year_id` (`get_year_id`).
  5. Fetch the numeric value for every (year_id, metric_id) pair
     (`get_metric_value`).
  6. Compute the desired percentage change with
     `percent_change_relative_to_later_year`.

Several auxiliary / distracting tools are included to make the environment
noisier (e.g. an alternative percentage-change formula that uses a different
base; a function that returns random facts).  They are *not* required for the
optimal solution but may entice a poorly-planned agent down the wrong path.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Tuple
import random

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed as public tools)
# ---------------------------------------------------------------------------

def _fetchall(sql: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(sql, params)
        return cur.fetchall()


def _fetchone(sql: str, params: Tuple = ()) -> Tuple:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results: %s, %s" % (sql, params))
        return row

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are importable by an autonomous agent
# ---------------------------------------------------------------------------

def list_metric_names() -> List[str]:
    """Return the *names* of all financial metrics known to the system.

    Example
    -------
    >>> list_metric_names()
    ['net_revenue', 'gross_revenue', 'operating_income', ...]
    """
    rows = _fetchall("SELECT name FROM metric_types ORDER BY name;")
    return [r[0] for r in rows]


def get_metric_id(metric_name: str) -> int:
    """Translate a human-readable metric *name* into an internal `metric_id`."""
    (metric_id,) = _fetchone(
        "SELECT metric_id FROM metric_types WHERE name = ?;", (metric_name,)
    )
    return int(metric_id)


def list_available_years() -> List[int]:
    """Return all calendar years for which *any* metric exists."""
    rows = _fetchall("SELECT DISTINCT year FROM financial_years ORDER BY year;")
    return [int(r[0]) for r in rows]


def list_years_for_metric(metric_name: str) -> List[int]:
    """Return calendar years that have *data* for the given metric name."""
    metric_id = get_metric_id(metric_name)
    rows = _fetchall(
        """
        SELECT fy.year
        FROM financial_metrics fm
        JOIN financial_years fy ON fy.year_id = fm.year_id
        WHERE fm.metric_id = ?
        ORDER BY fy.year;
        """,
        (metric_id,),
    )
    return [int(r[0]) for r in rows]


def get_year_id(year: int) -> int:
    """Convert a calendar year (e.g. 2017) into its surrogate `year_id`."""
    (year_id,) = _fetchone("SELECT year_id FROM financial_years WHERE year = ?;", (year,))
    return int(year_id)


def get_metric_value(year_id: int, metric_id: int) -> float:
    """Fetch `amount_millions` for the given `(year_id, metric_id)` pair."""
    (value,) = _fetchone(
        """
        SELECT amount_millions
        FROM financial_metrics
        WHERE year_id = ? AND metric_id = ?;
        """,
        (year_id, metric_id),
    )
    return float(value)

# ---------------------------------------------------------------------------
# Numerical helper tools
# ---------------------------------------------------------------------------

def percent_change_relative_to_later_year(earlier_value: float, later_value: float) -> float:
    """Compute percentage change, using the *later year's* value as baseline.

    Formula: (earlier - later) / later * 100
    """
    if later_value == 0:
        raise ZeroDivisionError("later_value must be non-zero")
    return (earlier_value - later_value) / later_value * 100.0


def percent_change_relative_to_earlier_year(earlier_value: float, later_value: float) -> float:
    """Alternative (and often more common) percentage change formula that uses
    the *earlier* year's value as the denominator.  Provided mainly as a
    distraction – it leads to a different numerical result for this task.

    Formula: (later - earlier) / earlier * 100
    """
    if earlier_value == 0:
        raise ZeroDivisionError("earlier_value must be non-zero")
    return (later_value - earlier_value) / earlier_value * 100.0

# ---------------------------------------------------------------------------
# Miscellaneous / decoy tools
# ---------------------------------------------------------------------------

def random_financial_fact() -> str:
    """Return a random, *plausible sounding* fact about corporate finance.
    Pure distraction – never needed for the correct answer.  Facts are chosen
    from a small hard-coded pool for reproducibility.
    """
    facts = [
        "The debt-to-equity ratio is often used to gauge a company's leverage.",
        "Free cash flow is a key indicator for dividend sustainability.",
        "A high current ratio may signal inefficient use of working capital.",
        "EBITDA is sometimes criticised because it ignores capital intensity.",
    ]
    random.seed(0xC0FFEE)
    return random.choice(facts)
