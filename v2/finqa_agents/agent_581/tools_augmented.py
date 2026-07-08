"""
Extended tool-set for the augmented synthetic finance environment.
-----------------------------------------------------------------
These functions provide an *indirect* route to the data required to
answer the question:

    "What is the net income margin for 2015?"

The underlying database schema (see `synthetic_db_generator_augmented.py`)
introduces a two-table design:

    reports(report_id, year, report_type)
    metrics(metric_id, report_id, name, value)

Multiple `report_type` variants exist for each year.  Only the
"proforma" report holds the ground-truth figures that align with the
original scenario.  The tools below are intentionally granular so that
an agent must perform several reasoning steps:

    1. Discover which report types exist for a year.
    2. Identify (or recall) that "proforma" is the desired variant.
    3. Obtain the corresponding report_id.
    4. Fetch individual metric values (net_sales, net_earnings).
    5. Compute the margin and format it as a percentage.

Additional convenience / distraction tools are provided as well – they
return perfectly valid data yet are *not* suited for the final answer
(e.g. they draw from the first report of a year, which may be an
"audited" or "forecast" variant with perturbed figures).  These exist to
increase the branching factor for an autonomous agent.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (NOT exposed)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[tuple]:
    """Run a query expected to return at most a single row."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchone()
    finally:
        conn.close()


def _fetch_all(query: str, params: tuple) -> List[tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools – discovery helpers
# ---------------------------------------------------------------------------

def list_available_report_types(year: int) -> List[str]:
    """Return the distinct set of report_type strings available for *year*."""
    rows = _fetch_all(
        "SELECT DISTINCT report_type FROM reports WHERE year = ? ORDER BY report_type;",
        (year,),
    )
    return [r[0] for r in rows]


def get_report_id(year: int, report_type: str) -> int:
    """Return the *first* report_id matching (year, report_type).
    Raises KeyError if no such report exists.
    """
    row = _fetch_one(
        "SELECT report_id FROM reports WHERE year = ? AND report_type = ? LIMIT 1;",
        (year, report_type),
    )
    if row is None:
        raise KeyError(f"Report not found for year={year}, type='{report_type}'.")
    return int(row[0])

# ---------------------------------------------------------------------------
# Public tools – metric access
# ---------------------------------------------------------------------------

def get_metric_by_report(report_id: int, metric_name: str) -> float:
    """Return the numeric *value* of *metric_name* for the given report_id."""
    row = _fetch_one(
        "SELECT value FROM metrics WHERE report_id = ? AND name = ? LIMIT 1;",
        (report_id, metric_name),
    )
    if row is None:
        raise KeyError(f"Metric '{metric_name}' not found for report_id={report_id}.")
    return float(row[0])


# Convenience but *potentially misleading* helper ---------------------------

def get_metric_first_report(year: int, metric_name: str) -> float:
    """Return *metric_name* taken from the numerically-lowest report_id for *year*.
    Note: depending on insertion order this may *not* correspond to the
    proforma figures.  It exists primarily as a distraction.
    """
    row = _fetch_one(
        """
        SELECT m.value
        FROM reports r
        JOIN metrics m ON m.report_id = r.report_id
        WHERE r.year = ? AND m.name = ?
        ORDER BY r.report_id ASC
        LIMIT 1;
        """,
        (year, metric_name),
    )
    if row is None:
        raise KeyError(f"Metric '{metric_name}' not found for year {year}.")
    return float(row[0])

# ---------------------------------------------------------------------------
# Public tools – maths & formatting (same semantics as original set)
# ---------------------------------------------------------------------------

def calculate_ratio(numerator: float, denominator: float) -> float:
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero while calculating ratio.")
    return numerator / denominator


def format_percentage(value: float, decimals: int = 1) -> str:
    pct_val = round(value * 100, decimals)
    return f"{pct_val:.{decimals}f}%"

# ---------------------------------------------------------------------------
# Module export list --------------------------------------------------------
# ---------------------------------------------------------------------------

__all__ = [
    "list_available_report_types",
    "get_report_id",
    "get_metric_by_report",
    "get_metric_first_report",
    "calculate_ratio",
    "format_percentage",
]