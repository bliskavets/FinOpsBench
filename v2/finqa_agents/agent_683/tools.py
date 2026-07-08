"""
High-level tools for interacting with the synthetic finance database.
--------------------------------------------------------------------
Every tool is a thin abstraction on top of the underlying SQLite data
base created by ``synthetic_db_generator.py``.  The goal is to provide
coarse-grained, human-readable functions that an autonomous agent can
compose to obtain the information required to answer questions about
financial metrics, without ever writing raw SQL itself.

For the current scenario the agent ultimately needs to figure out the
absolute change in the metric  *change in unrealized gains on derivative
instruments*  between two years (2006 and 2007).  In order to make the
solution multi-hop, we expose only elementary data-access primitives.
The agent therefore has to
    1. discover the metric values for each year via ``get_metric_amount``
       (two separate calls), and
    2. compute the absolute difference – either by reasoning internally
       or by optionally calling ``compute_absolute_difference``.

NOTE:  The database file is assumed to be located in the same directory
as this script and to be named ``synthetic_finance.db`` (the default
output of the DB generator).  If you change the DB path, update the
``_DB_PATH`` constant below accordingly.
"""

import sqlite3
from typing import List, Tuple, Optional

_DB_PATH = "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed to the agent)                                 #
###############################################################################

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Execute a SELECT query against the local SQLite DB and return rows."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tool functions                                                       #
###############################################################################

def list_available_metrics() -> List[str]:
    """Return a list of distinct metric names present in the database."""
    rows = _run_query(
        "SELECT DISTINCT metric_name FROM derivative_instrument_metrics ORDER BY metric_name;"
    )
    return [r[0] for r in rows]


def list_years_for_metric(metric_name: str) -> List[int]:
    """Return all years for which a given metric is stored (ascending)."""
    rows = _run_query(
        "SELECT year FROM derivative_instrument_metrics WHERE metric_name = ? ORDER BY year;",
        (metric_name,),
    )
    return [r[0] for r in rows]


def get_metric_amount(metric_name: str, year: int) -> Optional[int]:
    """Return the numeric amount for a metric in a given year.

    If the metric/year combination does not exist, ``None`` is returned.
    """
    rows = _run_query(
        """
        SELECT amount FROM derivative_instrument_metrics
        WHERE metric_name = ? AND year = ?
        """,
        (metric_name, year),
    )
    return rows[0][0] if rows else None


def compute_absolute_difference(value_a: int, value_b: int) -> int:
    """Return the absolute difference between two integer values."""
    return abs(value_a - value_b)


__all__ = [
    "list_available_metrics",
    "list_years_for_metric",
    "get_metric_amount",
    "compute_absolute_difference",
]