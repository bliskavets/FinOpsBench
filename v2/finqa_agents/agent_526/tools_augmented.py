"""tools_augmented.py
----------------------
A richer – and intentionally more fragmented – toolset that exposes *just the
right* abstractions over the augmented database created by
``synthetic_db_generator_augmented.py``.  The objective is to force an agent to
stitch together multiple pieces of information in order to answer the question

    "In millions, what was the total asset retirement obligations as of
    December 31 2007 and 2008 (for Marathon Oil)?"

The critical path ideally looks like this (five hops):

1. Resolve the company name → surrogate key (``get_company_id``)
2. Resolve the metric name  → surrogate key (``get_metric_id``)
3. Fetch 2007 amount using the two IDs (``get_metric_amount_for_year``)
4. Fetch 2008 amount using the two IDs (again ``get_metric_amount_for_year``)
5. Add the numbers (``add_two_numbers``)

Extra utilities that are *not* required but look potentially helpful are also
exposed to enlarge the action space.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple

_DB_FILE = "synthetic_finance.db"  # generator writes here by default

# -----------------------------------------------------------------------------
# Internal helpers (NOT visible to an agent directly)
# -----------------------------------------------------------------------------

def _query_single_value(sql: str, params: Tuple) -> int:
    """Run a SELECT that should return a single integer scalar."""
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no result for params=%s" % (params,))
        return int(row[0])
    finally:
        conn.close()


def _query_all_rows(sql: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Public tools (VISIBLE to the agent)
# -----------------------------------------------------------------------------


def get_company_id(company_name: str) -> int:
    """Return the surrogate *company_id* for a given company name.

    This is needed because the fact table uses integer foreign keys.
    """
    sql = "SELECT id FROM companies WHERE name = ?"
    return _query_single_value(sql, (company_name,))


def get_metric_id(metric_name: str) -> int:
    """Return the surrogate *metric_id* for a named financial metric."""
    sql = "SELECT id FROM metrics WHERE name = ?"
    return _query_single_value(sql, (metric_name,))


def get_metric_amount_for_year(company_id: int, metric_id: int, year: int) -> int:
    """Return the amount (in millions) recorded for *company_id • metric_id • year*."""
    sql = (
        "SELECT amount_mn FROM financials "
        "WHERE company_id = ? AND metric_id = ? AND year = ?"
    )
    return _query_single_value(sql, (company_id, metric_id, year))


def add_two_numbers(a: int, b: int) -> int:
    """Return *a + b* (simple arithmetic helper)."""
    return a + b

# ------------------------------
# Convenience / distraction APIs
# ------------------------------

def list_metrics_for_company(company_name: str) -> List[str]:
    """Return all metric *names* available for the given company.
    Purely informational – not required to solve the task.
    """
    cid = get_company_id(company_name)
    sql = (
        "SELECT m.name FROM financials f "
        "JOIN metrics m ON f.metric_id = m.id "
        "WHERE f.company_id = ? GROUP BY m.id ORDER BY m.name"
    )
    rows = _query_all_rows(sql, (cid,))
    return [r[0] for r in rows]


def get_years_with_data(company_name: str, metric_name: str) -> List[int]:
    """Return a sorted list of years for which the (company, metric) pair has data."""
    cid = get_company_id(company_name)
    mid = get_metric_id(metric_name)
    sql = (
        "SELECT year FROM financials "
        "WHERE company_id = ? AND metric_id = ? ORDER BY year"
    )
    rows = _query_all_rows(sql, (cid, mid))
    return [int(r[0]) for r in rows]
