import os
import sqlite3
from typing import List, Dict, Any, Union

"""
A richer collection of tools that operate on the **augmented** synthetic finance
SQLite database (the one produced by ``synthetic_db_generator_augmented.py``).

Design goals
============
1.  Multi-hop reasoning is required.  For instance, to read *operating profit*
    for 2005 the agent has to
       (a) resolve the canonical *segment_id* from a textual label or an alias;
       (b) obtain *metric_id* for the metric code/name;
       (c) retrieve the numeric value for the `(segment_id, metric_id, year)`
           tuple.
2.  The toolbox exposes very granular helpers and also several higher-level
    shortcuts **that deliberately return superfluous information** so that an
    agent must filter out what matters.
3.  All DB connections are read-only and short-lived.

Environment variable ``SYNTHETIC_DB_PATH`` can be set to point at the DB file.
Falls back to ``./synthetic_finance.db`` when unset.
"""

# ---------------------------------------------------------------------------
# Helpers (internal, NOT visible to the agent)
# ---------------------------------------------------------------------------

_DB_ENV_VAR = "SYNTHETIC_DB_PATH"
_DEFAULT_DB_PATH = "synthetic_finance.db"


def _db_path() -> str:
    """Return the path of the SQLite database file."""
    return os.getenv(_DB_ENV_VAR, _DEFAULT_DB_PATH)


def _fetch_one(sql: str, params: tuple = ()) -> Any:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No row returned. SQL={sql}, params={params}")
    return row[0]


def _fetch_all(sql: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_db_path())
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Public tools (agent-visible)
# ---------------------------------------------------------------------------

# 1.  Calendar helpers -------------------------------------------------------

def list_years(start_year: int, end_year: int) -> List[int]:
    """Return a list of consecutive calendar years (inclusive).

    Example
    -------
    >>> list_years(2004, 2006)
    [2004, 2005, 2006]
    """
    if start_year > end_year:
        raise ValueError("start_year cannot be after end_year")
    return list(range(start_year, end_year + 1))


# 2.  Segment helpers --------------------------------------------------------

def get_segment_id(name_or_alias: str) -> int:
    """Translate a human label (canonical name *or* alias) into an internal id.

    If ``name_or_alias`` matches more than one entry, the first match is
    returned (aliases are unique within a segment, so ambiguity is unlikely).
    """
    # First try the canonical name directly
    sql = "SELECT id FROM segments WHERE name = ?"
    rows = _fetch_all(sql, (name_or_alias,))
    if rows:
        return int(rows[0][0])

    # Then search in aliases
    sql_alias = (
        "SELECT segment_id FROM segment_aliases "
        "WHERE alias = ? ORDER BY segment_id LIMIT 1"
    )
    return int(_fetch_one(sql_alias, (name_or_alias,)))


def list_segment_aliases(segment_name: str) -> List[str]:
    """Return every alias recorded for the given canonical segment name."""
    sql = (
        "SELECT alias FROM segment_aliases "
        "WHERE segment_id = (SELECT id FROM segments WHERE name = ?)"
    )
    rows = _fetch_all(sql, (segment_name,))
    return [r[0] for r in rows]


# 3.  Metric helpers ---------------------------------------------------------

def get_metric_id(metric_code_or_name: str) -> int:
    """Return the internal id that corresponds to a metric code or full name."""
    # First attempt to match *code*
    sql_code = "SELECT id FROM metrics WHERE code = ?"
    rows = _fetch_all(sql_code, (metric_code_or_name,))
    if rows:
        return int(rows[0][0])

    # Fallback: try the *name*
    sql_name = "SELECT id FROM metrics WHERE name = ?"
    return int(_fetch_one(sql_name, (metric_code_or_name,)))


def list_available_metrics() -> List[Dict[str, Any]]:
    """Return all metric definitions as a list of dicts.

    Each dict has keys: ``id``, ``code``, ``name``, ``unit``.
    """
    sql = "SELECT id, code, name, unit FROM metrics ORDER BY id"
    rows = _fetch_all(sql)
    return [
        {"id": r[0], "code": r[1], "name": r[2], "unit": r[3]} for r in rows
    ]


# 4.  Fact-table access ------------------------------------------------------

def get_metric_value(
    segment_label: str,
    year: int,
    metric_code_or_name: str,
) -> float:
    """Read a single numeric metric value.

    Parameters
    ----------
    segment_label : str
        Canonical segment name or one of its aliases.
    year : int
        Calendar year.
    metric_code_or_name : str
        Either the short *code* (e.g. ``"OP"``) or the full *name*
        (``"operating_profit"``).
    """
    seg_id = get_segment_id(segment_label)
    metric_id = get_metric_id(metric_code_or_name)
    sql = (
        "SELECT value FROM metric_values "
        "WHERE segment_id = ? AND year = ? AND metric_id = ?"
    )
    return float(_fetch_one(sql, (seg_id, year, metric_id)))


def collect_metric_over_years(
    segment_label: str,
    metric_code_or_name: str,
    years: List[int],
) -> List[float]:
    """Return a list of metric values (same order as ``years``).

    This is a convenience wrapper around :pyfunc:`get_metric_value`.  It may
    return ``None`` for years where the metric is missing.
    """
    values: List[float] = []
    for yr in years:
        try:
            v = get_metric_value(segment_label, yr, metric_code_or_name)
        except ValueError:
            v = None  # Missing data – the caller can decide how to handle
        values.append(v)
    return values


# 5.  Generic math helpers ---------------------------------------------------

def compute_average(numbers: List[Union[int, float]]) -> float:
    """Arithmetic mean of *non-null* entries in ``numbers``.

    Raises ``ValueError`` if no valid numeric entries exist.
    """
    clean = [n for n in numbers if n is not None]
    if not clean:
        raise ValueError("No numeric data supplied to compute_average()")
    return sum(clean) / len(clean)


# 6.  Distraction helpers ----------------------------------------------------

def get_employee_count(segment_label: str, year: int) -> int:
    """Return employee headcount (a metric that is NOT needed for the task)."""
    return int(get_metric_value(segment_label, year, "employee_count"))
