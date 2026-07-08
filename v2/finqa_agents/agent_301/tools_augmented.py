import sqlite3
from typing import List, Union

"""
A richer toolkit operating on the augmented synthetic_finance.db produced by
synthetic_db_generator_augmented.py.

The tools are purposely granular so that an agent must chain several of them
(e.g. resolve an alias → obtain a metric name → fetch two yearly values →
run a percentage-change calculation).

A handful of extra utilities unrelated to the target KPI are also exposed to
increase the search/decision space.
"""

DB_PATH = "synthetic_finance.db"  # default location

###########################################################################
# Core helpers that an agent SHOULD use to reach the correct answer
###########################################################################

def list_all_metric_names() -> List[str]:
    """Return every distinct metric name present in the database (alphabetical)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_name FROM financial_metrics ORDER BY metric_name;")
        rows = cur.fetchall()
    return [m[0] for m in rows]


def list_aliases_for_metric(metric_name: str) -> List[str]:
    """Return all textual aliases that map to *metric_name* (if any)."""
    sql = (
        "SELECT alias FROM metric_aliases ma "
        "JOIN financial_metrics fm ON fm.id = ma.metric_id "
        "WHERE fm.metric_name = ? ORDER BY alias;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name,))
        rows = cur.fetchall()
    return [a[0] for a in rows]


def resolve_metric_alias(alias: str) -> str:
    """
    If *alias* is found in metric_aliases, return the canonical metric_name.
    Otherwise raise ValueError.
    """
    sql = (
        "SELECT fm.metric_name FROM financial_metrics fm "
        "JOIN metric_aliases ma ON ma.metric_id = fm.id "
        "WHERE ma.alias = ?;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (alias,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Alias '{alias}' cannot be resolved to a metric name.")
    return row[0]


def list_available_years() -> List[int]:
    """Return every calendar year contained in the calendar_years table (sorted)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM calendar_years ORDER BY year;")
        rows = cur.fetchall()
    return [y[0] for y in rows]


def get_metric_value(metric_name: str, year: int) -> float:
    """
    Fetch the amount_millions stored for (*metric_name*, *year*).
    Raises ValueError if the metric/year combination does not exist.
    """
    sql = (
        "SELECT mv.amount_millions FROM metric_values mv "
        "JOIN financial_metrics fm   ON fm.id  = mv.metric_id "
        "JOIN calendar_years cy      ON cy.id  = mv.year_id  "
        "WHERE fm.metric_name = ? AND cy.year = ?;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No entry found for metric '{metric_name}' in calendar year {year}."
        )
    return row[0]


def calculate_percentage_change(old_value: float, new_value: float, *, rounding: str = "nearest") -> str:
    """
    Compute ((new - old) / old) * 100.
    If *rounding* == "nearest", round to nearest whole number and append '%'.
    Otherwise return the exact float as a string with a '%' suffix (4-dp).
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must not be zero when calculating % change")
    pct = (new_value - old_value) / old_value * 100.0
    if rounding == "nearest":
        return f"{round(pct)}%"
    else:
        return f"{pct:.4f}%"

###########################################################################
# Distraction / supplementary helpers (not required for the correct plan)
###########################################################################

def get_random_note(year: int) -> str:
    """Return a single arbitrary note entry for the specified year (if any)."""
    sql = (
        "SELECT note_text FROM notes n "
        "JOIN calendar_years cy ON cy.id = n.year_id "
        "WHERE cy.year = ? ORDER BY RANDOM() LIMIT 1;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No notes available for year {year}.")
    return row[0]


def sum_metric_over_year_range(metric_name: str, start_year: int, end_year: int) -> float:
    """Sum *metric_name* amounts across [start_year, end_year] inclusive."""
    if end_year < start_year:
        raise ValueError("end_year must be >= start_year")
    sql = (
        "SELECT SUM(mv.amount_millions) FROM metric_values mv "
        "JOIN financial_metrics fm ON fm.id  = mv.metric_id "
        "JOIN calendar_years cy   ON cy.id  = mv.year_id  "
        "WHERE fm.metric_name = ? AND cy.year BETWEEN ? AND ?;"
    )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, (metric_name, start_year, end_year))
        row = cur.fetchone()
    return row[0] if row[0] is not None else 0.0
