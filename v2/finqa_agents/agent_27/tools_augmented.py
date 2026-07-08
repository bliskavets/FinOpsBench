"""
Augmented toolset for the synthetic finance environment.
-------------------------------------------------------
These functions provide **controlled** access to the richer database that is
created by `synthetic_db_generator_augmented.py`.

Design principles:
    • No direct SQL execution is exposed to the agent – every interaction must
      go through a narrowly-scoped helper.
    • The path to the final answer requires the agent to chain **multiple tool
      calls**.  A plausible minimal chain is:
          1. get_metric_value_by_name("operating_profit_margin_adj", 2016)
          2. get_metric_value_by_name("operating_profit_margin_adj", 2015)
          3. compute_difference(later_value, earlier_value)
          4. format_as_percentage(diff)
      However, the agent could decide to make the path longer using the more
      granular helpers such as `get_metric_id()` and `get_year_id()`.
    • Several *distractor* tools are included; they query segment-level data or
      return lists of available metrics, none of which is strictly required to
      solve the question but may lure less disciplined agents.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"  # Default location used by the augmented DB

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed to the agent via __all__)
# ---------------------------------------------------------------------------

def _connect():
    """Return a context-managed SQLite connection to the synthetic DB."""
    return sqlite3.connect(DB_PATH)


def _lookup_single_integer(cur: sqlite3.Cursor, sql: str, params: Tuple) -> int:
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("No row found for the supplied query parameters.")
    return int(row[0])


def _fetch_metric_value(metric_id: int, year_id: int) -> Tuple[float, str]:
    """Fetch the *value* and *unit* from metric_values given ids."""
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value, unit
              FROM metric_values
             WHERE metric_id = ?
               AND year_id   = ?
            """,
            (metric_id, year_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No metric value found for metric_id={metric_id}, year_id={year_id}."
            )
        return float(row[0]), row[1]

# ---------------------------------------------------------------------------
# Public tools (exposed to the agent)
# ---------------------------------------------------------------------------

__all__ = [
    "list_available_metrics",
    "get_metric_id",
    "get_year_id",
    "get_metric_value",
    "get_metric_value_by_name",
    "get_segment_metric_value",
    "compute_difference",
    "format_as_percentage",
]


def list_available_metrics() -> List[str]:
    """Return a list of **all** metric names available in the database.

    This function may help the agent discover which metric identifier it needs
    to query.  It is *not* necessary for the optimal solution path, thus it
    serves as a mild distractor.
    """
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM metrics ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_metric_id(metric_name: str) -> int:
    """Translate a metric *name* into its internal **metric_id** key.

    Raises
    ------
    ValueError
        If the metric name does not exist in the database.
    """
    with _connect() as conn:
        cur = conn.cursor()
        metric_id = _lookup_single_integer(
            cur, "SELECT metric_id FROM metrics WHERE name = ?", (metric_name,)
        )
    return metric_id


def get_year_id(year: int) -> int:
    """Translate a calendar year (e.g. 2016) into its internal **year_id** key."""
    with _connect() as conn:
        cur = conn.cursor()
        year_id = _lookup_single_integer(
            cur, "SELECT year_id FROM years WHERE year = ?", (year,)
        )
    return year_id


def get_metric_value(metric_id: int, year_id: int) -> float:
    """Return the numeric *value* for a given `metric_id` and `year_id`.

    Parameters
    ----------
    metric_id : int
        Internal identifier of the metric (see `get_metric_id`).
    year_id : int
        Internal identifier of the year  (see `get_year_id`).

    Returns
    -------
    float
        The stored value (unit is ignored here – see fetch helper).
    """
    value, _unit = _fetch_metric_value(metric_id, year_id)
    return value


def get_metric_value_by_name(metric_name: str, year: int) -> float:
    """Convenience wrapper that allows the agent to fetch a metric value **without**
    having to deal with lookup table IDs.  Internally this calls
    `get_metric_id`, `get_year_id`, and then `get_metric_value`.
    """
    m_id = get_metric_id(metric_name)
    y_id = get_year_id(year)
    return get_metric_value(m_id, y_id)

# ---------------------------------------------------------------------------
# Distractor / supplemental tools
# ---------------------------------------------------------------------------

def get_segment_metric_value(segment_name: str, metric_name: str, year: int) -> float:
    """Return a metric value for a specific *business segment* (mostly noise).

    None of the segment-level data is required for the evaluation question, but
    the tool exists to inflate the potential search space.
    """
    with _connect() as conn:
        cur = conn.cursor()
        segment_id = _lookup_single_integer(
            cur, "SELECT segment_id FROM segments WHERE name = ?", (segment_name,)
        )
        metric_id = get_metric_id(metric_name)
        year_id = get_year_id(year)

        cur.execute(
            """
            SELECT value, unit
              FROM segment_metric_values
             WHERE segment_id = ? AND metric_id = ? AND year_id = ?
            """,
            (segment_id, metric_id, year_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No segment metric value found for {segment_name}, {metric_name}, {year}."
            )
        return float(row[0])

# ---------------------------------------------------------------------------
# Generic helpers (math / formatting) – identical to the non-augmented tools
# ---------------------------------------------------------------------------

def compute_difference(later_value: Union[int, float], earlier_value: Union[int, float]) -> float:
    """Compute *later − earlier* and round to one decimal place."""
    return round(float(later_value) - float(earlier_value), 1)


def format_as_percentage(value: Union[int, float]) -> str:
    """Format a numeric value with one decimal place followed by a percent sign."""
    return f"{float(value):.1f}%"