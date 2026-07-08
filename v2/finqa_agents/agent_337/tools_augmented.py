"""tools_augmented.py

Higher-level helper functions that expose a narrow interface to the augmented
SQLite database produced by ``synthetic_db_generator_augmented.py``.  The goal
is to force agents to chain several tools together in order to retrieve the
necessary information while simultaneously adding distracting API surface that
is **not** required for solving the original task.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

# NB: the evaluation harness creates the DB under the same file name.
DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helpers (internal – not meant to be used by the agent directly)
# ---------------------------------------------------------------------------


def _connect():
    """Return a *new* SQLite connection (auto-closes on GC)."""
    return sqlite3.connect(DB_PATH)


def _fetchall(query: str, params: tuple = ()) -> list[tuple]:
    with _connect() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _fetchone(query: str, params: tuple = ()) -> Optional[tuple]:
    rows = _fetchall(query, params)
    return rows[0] if rows else None

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these functions are exposed to the language agent
# ---------------------------------------------------------------------------


def list_all_entities() -> List[str]:
    """Return names of *all* entities stored in the database (companies, indices, …)."""
    rows = _fetchall("SELECT name FROM entities ORDER BY name;")
    return [r[0] for r in rows]


def list_entities_by_category(category: str) -> List[str]:
    """Return entity names that belong to the given category (case-insensitive).

    Examples
    --------
    >>> list_entities_by_category("Company")
    ['Apple', 'PMI', 'Tesla']
    """
    rows = _fetchall(
        """
        SELECT name FROM entities
        WHERE LOWER(category) = LOWER(?)
        ORDER BY name;
        """,
        (category,),
    )
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Date-oriented helpers
# ---------------------------------------------------------------------------


def list_dates_for_entity(entity_name: str, *, metric_code: str = "cumulative_return") -> List[str]:
    """Return **all** date texts where `entity_name` has a value for the metric.

    The list is ordered chronologically (oldest first)."""
    rows = _fetchall(
        """
        SELECT d.date_text
        FROM metrics m
          JOIN dates   d ON d.id   = m.date_id
          JOIN entities e ON e.id   = m.entity_id
        WHERE e.name = ? AND m.metric_code = ?
        ORDER BY d.year, d.month, d.day;
        """,
        (entity_name, metric_code),
    )
    return [r[0] for r in rows]


def list_dates_in_year(year: int) -> List[str]:
    """Return all date strings that fall within the specified calendar year."""
    rows = _fetchall(
        "SELECT date_text FROM dates WHERE year = ? ORDER BY month, day;", (year,)
    )
    return [r[0] for r in rows]


# ---------------------------------------------------------------------------
# Metric value retrieval
# ---------------------------------------------------------------------------


def get_metric_value(entity_name: str, date_text: str, *, metric_code: str = "cumulative_return") -> float:
    """Return the numeric *value* of `metric_code` for `entity_name` at `date_text`.

    Raises a `ValueError` if the triple does not exist.
    """
    row = _fetchone(
        """
        SELECT m.value
        FROM metrics m
          JOIN dates   d ON d.id   = m.date_id
          JOIN entities e ON e.id   = m.entity_id
        WHERE e.name = ?
          AND d.date_text = ?
          AND m.metric_code = ?;
        """,
        (entity_name, date_text, metric_code),
    )
    if row is None:
        raise ValueError(
            f"No value for entity '{entity_name}', date '{date_text}', metric '{metric_code}'."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Convenience wrappers (some are distractions)
# ---------------------------------------------------------------------------


def get_dividend_yield(entity_name: str, date_text: str) -> float:
    """Return *dividend yield* for the entity at the given date (distractor)."""
    return get_metric_value(entity_name, date_text, metric_code="dividend_yield")


def get_latest_date_for_metric(entity_name: str, *, metric_code: str = "cumulative_return") -> str:
    """Return the **latest** date (as text) for which the metric is available.

    If multiple entries share the same latest year the chronologically last
    one (by month/day) is returned."""
    dates = list_dates_for_entity(entity_name, metric_code=metric_code)
    if not dates:
        raise ValueError(f"Entity '{entity_name}' has no data for metric '{metric_code}'.")
    return dates[-1]  # list_dates_for_entity is ordered oldest→newest
