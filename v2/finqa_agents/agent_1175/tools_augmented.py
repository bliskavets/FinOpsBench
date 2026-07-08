"""tools_augmented.py
A collection of high-level, human-readable tools that expose *partial* access to
an augmented synthetic finance database.  The schema (created by
`synthetic_db_generator_augmented.py`) consists of three tables:

    segments(id, name)
    business_units(id, segment_id, name)
    financials(id, unit_id, year, metric, value)

All monetary values are stored *in millions*.

The tools are deliberately designed so that answering the target question
(average operating profit for Electronic Systems, 2008-2010) requires **more
than one hop**:

  1. Discover the business-unit decomposition of the segment.
  2. Retrieve each unit’s operating profit for each year.
  3. Aggregate across units (sum) to obtain a segment-level number.
  4. Repeat for the three years and compute the average.

A few extra / distractor tools are included to increase the search space for an
agentic solver.
"""
from __future__ import annotations

import sqlite3
from typing import List

_DB_PATH: str = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper – *NOT* exposed as a tool
# ---------------------------------------------------------------------------

def _query_db(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query against the SQLite database and return all rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_business_units(segment_name: str) -> List[str]:
    """
    Return the names of all business units that belong to *segment_name*.

    Example:
        >>> list_business_units("Electronic Systems")
        ["Mission Systems & Sensors", "Missiles & Fire Control", "Global Training & Logistics"]
    """
    rows = _query_db(
        """
        SELECT bu.name
        FROM business_units AS bu
        JOIN segments AS s ON s.id = bu.segment_id
        WHERE s.name = ?
        ORDER BY bu.name
        """,
        (segment_name,),
    )
    return [r[0] for r in rows]


def get_unit_operating_profit(unit_name: str, year: int) -> float:
    """
    Fetch *unit_name*'s operating profit for *year* (in millions).

    Raises ValueError if no such record exists.
    """
    rows = _query_db(
        """
        SELECT f.value
        FROM financials  AS f
        JOIN business_units AS bu ON bu.id = f.unit_id
        WHERE bu.name = ? AND f.year = ? AND f.metric = 'operating_profit'
        LIMIT 1
        """,
        (unit_name, year),
    )
    if not rows:
        raise ValueError(f"No operating-profit entry for unit '{unit_name}', year {year}.")
    return float(rows[0][0])


def list_years_with_operating_profit(segment_name: str) -> List[int]:
    """
    Return all fiscal years for which *segment_name* has *any* operating-profit
    data recorded (examines the underlying units).
    """
    rows = _query_db(
        """
        SELECT DISTINCT f.year
        FROM financials AS f
        JOIN business_units AS bu ON bu.id = f.unit_id
        JOIN segments AS s ON s.id = bu.segment_id
        WHERE s.name = ? AND f.metric = 'operating_profit'
        ORDER BY f.year
        """,
        (segment_name,),
    )
    return [int(r[0]) for r in rows]


def sum_numbers(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.  Expects a non-empty list."""
    if not values:
        raise ValueError("sum_numbers() received an empty list")
    return float(sum(values))


def average_numbers(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.  Expects a non-empty list."""
    if not values:
        raise ValueError("average_numbers() received an empty list")
    return float(sum(values)) / len(values)

# ---------------------------------------------------------------------------
# Distractor / auxiliary tools (not needed for the correct plan but provided
# to enlarge the action space).  These tools intentionally expose other
# metrics or partial aggregations that may look useful but are unnecessary for
# the target question.
# ---------------------------------------------------------------------------

def get_unit_net_sales(unit_name: str, year: int) -> float:
    """Return *unit_name*'s net sales for *year* (in millions)."""
    rows = _query_db(
        """
        SELECT value
        FROM financials AS f
        JOIN business_units AS bu ON bu.id = f.unit_id
        WHERE bu.name = ? AND f.year = ? AND f.metric = 'net_sales'
        LIMIT 1
        """,
        (unit_name, year),
    )
    if not rows:
        raise ValueError(f"No net-sales entry for unit '{unit_name}', year {year}.")
    return float(rows[0][0])


def get_unit_operating_margin(unit_name: str, year: int) -> float:
    """Return *unit_name*'s operating margin (%) for *year*."""
    rows = _query_db(
        """
        SELECT value
        FROM financials AS f
        JOIN business_units AS bu ON bu.id = f.unit_id
        WHERE bu.name = ? AND f.year = ? AND f.metric = 'operating_margin'
        LIMIT 1
        """,
        (unit_name, year),
    )
    if not rows:
        raise ValueError(f"No operating-margin entry for unit '{unit_name}', year {year}.")
    return float(rows[0][0])
