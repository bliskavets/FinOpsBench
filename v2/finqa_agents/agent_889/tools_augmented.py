"""tools_augmented.py
========================
High-level, human-readable tool layer that sits on top of the augmented
synthetic_finance.db produced by synthetic_db_generator_augmented.py.
The goal is to expose *just enough* abstractions for an agent to obtain the
correct answer while surrounding it with additional (mostly irrelevant)
capabilities that can act as distractors.

Design guidelines
-----------------
1. *No* direct SQL access for the agent – every interaction must go through a
   Python function defined here.
2. Provide multiple hops to the solution.  For instance, discovering the set of
   "analysis-eligible" fiscal years first and then querying each year’s metric
   values.
3. Introduce extra tools that are realistic yet unnecessary for solving the
   current task (e.g. quarterly numbers, scenario notes, statistical helpers).
   They serve as decoys and increase the reasoning complexity.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from statistics import mean, median
from typing import List, Dict, Any, Tuple

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed to the agent)
###############################################################################

def _open_conn() -> sqlite3.Connection:
    if not _DB_PATH.exists():  # pragma: no cover – defensive
        raise FileNotFoundError(
            "Database file 'synthetic_finance.db' is missing. Run the "
            "synthetic_db_generator_augmented.py script first."
        )

    conn = sqlite3.connect(f"file:{_DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn

###############################################################################
# Public tools – can be called by an LLM agent through the smol-agents runtime
###############################################################################

def list_available_metric_codes() -> List[str]:
    """Return all metric codes present in the catalog (e.g. 'OPMARGIN')."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT metric_code FROM metric_catalog ORDER BY metric_code;")
        return [row[0] for row in cur.fetchall()]


def get_metric_name(metric_code: str) -> str:
    """Translate a metric code to its descriptive name.

    Example: 'OPMARGIN' -> 'Operating Margin'. Raises KeyError if unknown.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            "SELECT metric_name FROM metric_catalog WHERE metric_code = ?;",
            (metric_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Metric code '{metric_code}' not found in catalog.")
        return str(row[0])


def list_fiscal_years(*, analysis_only: bool = True, descending: bool = True) -> List[int]:
    """Return a list of fiscal years.

    Parameters
    ----------
    analysis_only : If True (default) only years flagged with
                    include_in_analysis = 1 are returned.
    descending    : Sort order.  Default True returns newest first.
    """
    sql = "SELECT year FROM dimension_year"
    if analysis_only:
        sql += " WHERE include_in_analysis = 1"
    sql += " ORDER BY year " + ("DESC" if descending else "ASC")
    with _open_conn() as conn:
        cur = conn.execute(sql)
        return [row[0] for row in cur.fetchall()]


def get_year_attributes(year: int) -> Dict[str, Any]:
    """Return a dictionary of attributes for the given fiscal year."""
    with _open_conn() as conn:
        cur = conn.execute(
            "SELECT year, description, include_in_analysis FROM dimension_year WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(f"Fiscal year {year} not found.")
        return dict(row)


def fetch_metric_value(year: int, metric_code: str) -> float:
    """Return the *yearly* numeric value for the specified metric code.

    This is the canonical tool for retrieving operating margin (metric_code
    'OPMARGIN'), revenue ('REVENUE'), etc.
    """
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT value
            FROM   fact_financial_metric
            WHERE  year = ? AND metric_code = ?;
            """,
            (year, metric_code),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"Metric '{metric_code}' for year {year} is not available in the database."
            )
        return float(row[0])

###############################################################################
# Statistical helper tools (these *are* needed but also usable elsewhere)
###############################################################################

def calculate_average(values: List[float]) -> float:
    """Arithmetic mean of a sequence of numbers. Raises ValueError on empty input."""
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return mean(values)


def calculate_median(values: List[float]) -> float:
    """Median – mostly a decoy but could be useful in other tasks."""
    if not values:
        raise ValueError("Cannot compute median of an empty list.")
    return median(values)


def absolute_difference(a: float, b: float, *, decimals: int = 2) -> float:
    """Absolute difference |a - b| rounded to the desired number of decimals."""
    return round(abs(a - b), decimals)


def format_percentage(value: float) -> str:
    """Convert numeric value to a percentage string (e.g. 0.87 -> '0.87%')."""
    return f"{value}%"

###############################################################################
# *Decoy* quarterly-level tools – unnecessary for the current question
###############################################################################

def list_quarters() -> List[int]:
    """Return valid quarter identifiers (always 1..4)."""
    return [1, 2, 3, 4]


def fetch_quarterly_metric_value(year: int, quarter: int, metric_code: str) -> float:
    """Quarter-granularity metric (decoy)."""
    if quarter not in list_quarters():
        raise ValueError("Quarter must be 1, 2, 3 or 4.")
    with _open_conn() as conn:
        cur = conn.execute(
            """
            SELECT value FROM quarterly_financial_metric
            WHERE year = ? AND quarter = ? AND metric_code = ?;
            """,
            (year, quarter, metric_code),
        )
        row = cur.fetchone()
        if row is None:
            raise KeyError(
                f"Quarterly metric '{metric_code}' for {year}-Q{quarter} not found."
            )
        return float(row[0])

###############################################################################
# Narrative / miscellaneous (noise) tools
###############################################################################

def get_random_scenario_note() -> str:
    """Return one random textual scenario note (pure noise)."""
    with _open_conn() as conn:
        cur = conn.execute("SELECT note FROM scenario_notes ORDER BY RANDOM() LIMIT 1;")
        row = cur.fetchone()
        return str(row[0]) if row else ""
