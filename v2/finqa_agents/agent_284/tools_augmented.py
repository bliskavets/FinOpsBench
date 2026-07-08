"""tools_augmented.py
Extended toolset that works with the *augmented* synthetic database produced
by `synthetic_db_generator_augmented.py`.

The schema is intentionally more complex than the minimal version.  The core
entities are:
    years(year_id INTEGER PRIMARY KEY)
    financial_metrics(metric_id INTEGER PRIMARY KEY, name TEXT UNIQUE)
    metric_values(year_id, metric_id, value REAL)

We expose several granular tools so that an agent has to perform multiple
steps (and therefore multiple tool calls) to obtain the data that is needed
for answering the target question.  A few extra / distractor tools are also
provided.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed directly as tools) ---------------------------
# ---------------------------------------------------------------------------


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* connection to the synthetic finance DB."""
    # URI with `mode=ro` prevents accidental writes.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
# TOOL 1 – discovery helpers -------------------------------------------------
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return a list of all metric names present in the database."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT name FROM financial_metrics ORDER BY name;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years stored in the database."""
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year_id FROM years ORDER BY year_id;")
        return [int(row[0]) for row in cur.fetchall()]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 2 – ID lookup helpers -------------------------------------------------
# ---------------------------------------------------------------------------

def get_year_id(year: Union[int, str]) -> int:
    """Return the *year_id* corresponding to a fiscal year.
    In the current schema the year itself *is* the primary key, but this helper
    forces the agent to perform the indirection explicitly.
    """
    year_int = int(year)
    conn = _get_connection()
    try:
        cur = conn.execute("SELECT year_id FROM years WHERE year_id = ?;", (year_int,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year_int} not found in DB.")
        return int(row[0])
    finally:
        conn.close()


def get_metric_id(metric_name: str) -> int:
    """Return the *metric_id* for a given metric name (case-insensitive)."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT metric_id FROM financial_metrics WHERE LOWER(name) = LOWER(?);",
            (metric_name,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric '{metric_name}' not found in DB.")
        return int(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# TOOL 3 – value retrieval ---------------------------------------------------
# ---------------------------------------------------------------------------

def get_metric_value_by_ids(year_id: int, metric_id: int) -> float:
    """Return the numeric value stored for *(year_id, metric_id)* pair."""
    conn = _get_connection()
    try:
        cur = conn.execute(
            """
            SELECT value FROM metric_values
            WHERE year_id = ? AND metric_id = ?;
            """,
            (year_id, metric_id),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No value found for year_id={year_id}, metric_id={metric_id}."
            )
        return float(row[0])
    finally:
        conn.close()


# Convenience wrapper combining the above three steps -----------------------

def get_metric_value(year: Union[int, str], metric_name: str) -> float:
    """Return the value for *metric_name* in *year* (simple wrapper).
    This still performs two DB look-ups internally but keeps the public API
    straightforward for agents that learn the abstraction.
    """
    yid = get_year_id(year)
    mid = get_metric_id(metric_name)
    return get_metric_value_by_ids(yid, mid)

# ---------------------------------------------------------------------------
# TOOL 4 – basic arithmetic helpers -----------------------------------------
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> str:
    """Return the percentage change from *old_value* → *new_value* as a string.

    The result is rounded to the nearest whole percent; negative numbers are
    prefixed with a minus sign, positive numbers have no explicit plus sign so
    that output such as "-19%" or "0%" matches common financial reporting.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero.")

    pct_raw = (new_value - old_value) / old_value * 100
    pct = round(pct_raw)
    return f"{pct}%"

# ---------------------------------------------------------------------------
# TOOL 5 – distractor utilities ---------------------------------------------
# ---------------------------------------------------------------------------

def get_dummy_metric_alpha(year: Union[int, str]) -> float:
    """Return the synthetic 'dummy_metric_alpha' value for a given year.
    This metric is *irrelevant* for the target question and exists purely to
    increase the action space for the agent.
    """
    return get_metric_value(year, "dummy_metric_alpha")


def convert_to_basis_points(percentage_value: float) -> float:
    """Utility to convert a percentage (e.g. 1.5) to basis points (150)."""
    return float(percentage_value) * 100.0

# ---------------------------------------------------------------------------
# __all__ declaration --------------------------------------------------------
# ---------------------------------------------------------------------------

__all__ = [
    "list_available_metrics",
    "list_available_years",
    "get_year_id",
    "get_metric_id",
    "get_metric_value_by_ids",
    "get_metric_value",
    "calculate_percentage_change",
    "get_dummy_metric_alpha",
    "convert_to_basis_points",
]