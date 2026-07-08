"""tools_augmented.py
-------------------------------------------------
A richer set of tool abstractions on top of the *augmented* SQLite database
created by `synthetic_db_generator_augmented.py`.

Design goals
============
1.  Provide discovery helpers (e.g. list of categories / metrics) so that an
    agent can explore what information is available.
2.  Give fine-grained accessors that require the *metric code* **and** the
    *fiscal year* – this forces at least two hops: (i) find / recall the
    correct fiscal year from the scenario description, (ii) obtain the values.
3.  Keep a couple of convenience wrappers for the specific metrics that are
    needed to solve the original QA task, but *still* require the agent to
    supply the year explicitly.
4.  Add several distractor helpers so that the toolset looks realistic and a
    careless agent might follow the wrong path.
"""

from __future__ import annotations

import sqlite3
from typing import List, Optional, Tuple

###############################################################################
# Internal configuration & helpers
###############################################################################

_DB_PATH = "synthetic_finance.db"  # default file name used by the generators


def _fetchall(sql: str, params: tuple | None = None) -> List[tuple]:
    """Utility wrapper that runs the query and returns *all* rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    rows = cur.fetchall()
    conn.close()
    return rows


def _fetchone(sql: str, params: tuple | None = None) -> tuple | None:
    """Return a single row (or None)."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params or ())
    row = cur.fetchone()
    conn.close()
    return row


def _get_metric_value(metric_code: str, fiscal_year: int) -> Optional[float]:
    """Internal helper that joins the 3 tables and returns the value.

    Returns None if no record matches.
    """
    sql = """
        SELECT mv.value_percentage
          FROM metrics      AS m
          JOIN metric_values AS mv ON mv.metric_id = m.id
         WHERE m.metric_code = ?
           AND mv.fiscal_year = ?
         LIMIT 1;
    """
    row = _fetchone(sql, (metric_code, fiscal_year))
    return None if row is None else float(row[0])

###############################################################################
# Publicly exposed discovery helpers
###############################################################################


def list_categories() -> List[str]:
    """Return the list of category names available in the database."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name;")
    return [r[0] for r in rows]


def list_metrics_in_category(category_name: str) -> List[str]:
    """List *metric codes* that belong to a given category name (case-sensitive)."""
    sql = """
        SELECT m.metric_code
          FROM metrics AS m
          JOIN categories AS c ON c.id = m.category_id
         WHERE c.name = ?
         ORDER BY m.metric_code;
    """
    rows = _fetchall(sql, (category_name,))
    return [r[0] for r in rows]


def describe_metric(metric_code: str) -> Optional[str]:
    """Return the human-readable label/description for a metric code."""
    row = _fetchone("SELECT metric_label FROM metrics WHERE metric_code = ?;", (metric_code,))
    return None if row is None else row[0]

###############################################################################
# General purpose accessor
###############################################################################


def get_metric_value(metric_code: str, fiscal_year: int) -> Optional[float]:
    """Generic accessor returning the *numeric percentage* for (metric, year)."""
    return _get_metric_value(metric_code, fiscal_year)

###############################################################################
# Dedicated helpers for the most common capital assumption metrics
###############################################################################


def get_weighted_avg_risk_free_rate(year: int) -> Optional[float]:
    """Return the weighted-average risk-free rate (%) for a given fiscal year."""
    return _get_metric_value("weighted_avg_risk_free_rate", year)


def get_dividend_yield(year: int) -> Optional[float]:
    """Return the dividend yield (%) for a given fiscal year."""
    return _get_metric_value("dividend_yield", year)

###############################################################################
# Additional distractor helpers (non-essential to the task)
###############################################################################


def get_weighted_avg_volatility(year: int) -> Optional[float]:
    """Return the weighted-average volatility (%) for a given year."""
    return _get_metric_value("weighted_avg_volatility", year)


def get_random_market_metric(year: int) -> Tuple[str, float] | None:
    """Pick *one* random metric from the 'market_metrics' category for a year.

    Used purely as a distractor / demonstration of more complex tooling.
    """
    import random

    codes = list_metrics_in_category("market_metrics")
    if not codes:
        return None
    metric_code = random.choice(codes)
    value = _get_metric_value(metric_code, year)
    return metric_code, value if value is not None else float("nan")

###############################################################################
# Comparison helper (multi-hop shortcut)
###############################################################################


def compare_two_metrics(metric_code_a: str, metric_code_b: str, year: int) -> Optional[str]:
    """Compare two metrics for a given year.

    Returns one of: "A>B", "A<B", "A=B" or None if missing data.
    """
    val_a = _get_metric_value(metric_code_a, year)
    val_b = _get_metric_value(metric_code_b, year)

    if val_a is None or val_b is None:
        return None
    if val_a > val_b:
        return "A>B"
    if val_a < val_b:
        return "A<B"
    return "A=B"  # equal
