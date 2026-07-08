"""tools_augmented.py
----------------------
A richer set of tools built on top of the *augmented* synthetic database
(`synthetic_finance.db`).  The tools purposely expose information at
different granularities so that answering the target question requires a
multi-hop chain of calls (as opposed to a single direct query).

All public-facing functions include short docstrings: these will be shown
to the agent and therefore act as the formal *tool specification*.
"""

from __future__ import annotations

import sqlite3
from functools import lru_cache
from typing import Dict, List, Literal, Union

# ---------------------------------------------------------------------------
# Internal DB helper
# ---------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # Default path used by the generators


def _get_connection() -> sqlite3.Connection:
    """Return a cached sqlite3 connection to the synthetic DB."""

    @lru_cache(maxsize=1)
    def _cached_connect() -> sqlite3.Connection:
        return sqlite3.connect(DB_PATH)

    return _cached_connect()


# ---------------------------------------------------------------------------
# Core tools for derivative-related data (needed to solve the task)
# ---------------------------------------------------------------------------


def list_available_derivative_metrics(year: int) -> List[str]:
    """Return a list of all derivative metric names stored for *year*.

    Example metric names include "fair_value_receivables", "gross_notional",
    etc.  The returned list can be used together with
    `get_specific_derivative_metric` to fetch a concrete value.
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT dm.metric_name
        FROM derivative_metrics dm
        JOIN years y   ON y.year_id = dm.year_id
        WHERE y.fiscal_year = ?
        ORDER BY dm.metric_name ASC;
        """,
        (year,),
    )
    return [row[0] for row in cur.fetchall()]


def get_specific_derivative_metric(year: int, metric_name: str) -> float:
    """Return the numeric *value_billion* (in USD billions) for a given
    *year* and *metric_name* from the derivative_metrics table.
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT dm.value_billion
        FROM derivative_metrics dm
        JOIN years y ON y.year_id = dm.year_id
        WHERE y.fiscal_year = ? AND dm.metric_name = ?;
        """,
        (year, metric_name),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Metric '{metric_name}' not found for fiscal year {year}."
        )
    return float(row[0])


# Convenience wrapper – may or may not be used by the reasoning chain

def get_fair_value_derivative_receivables(year: int) -> float:
    """Directly retrieve *fair_value_receivables* for a given *year*."""

    return get_specific_derivative_metric(year, "fair_value_receivables")


# ---------------------------------------------------------------------------
# Generic utility tools (arithmetic & comparisons)
# ---------------------------------------------------------------------------


def compare_two_numbers(
    first: Union[int, float],
    second: Union[int, float],
) -> Literal["greater", "less", "equal"]:
    """Compare *first* to *second* and return an enum-like string result."""

    if first > second:
        return "greater"
    if first < second:
        return "less"
    return "equal"


# ---------------------------------------------------------------------------
# Distractor / supplementary tools (NOT needed for the final answer)
# ---------------------------------------------------------------------------


def get_segment_financial_metric(
    segment_name: str,
    year: int,
    metric_name: str,
) -> float:
    """Return a financial metric (e.g. revenue) for a given business segment.

    This tool accesses *segment_financials* and is **irrelevant** to the
    derivative receivables question – its presence adds possible
    distraction for the agent.
    """

    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT sf.amount_billion
        FROM segment_financials sf
        JOIN business_segments bs ON bs.segment_id = sf.segment_id
        JOIN years y             ON y.year_id = sf.year_id
        WHERE bs.segment_name = ?
          AND y.fiscal_year    = ?
          AND sf.metric_name   = ?;
        """,
        (segment_name, year, metric_name),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for {segment_name}/{metric_name} in {year} found."
        )
    return float(row[0])


__all__ = [
    "list_available_derivative_metrics",
    "get_specific_derivative_metric",
    "get_fair_value_derivative_receivables",
    "compare_two_numbers",
    "get_segment_financial_metric",  # distractor
]