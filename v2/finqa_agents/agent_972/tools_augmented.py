import sqlite3
from typing import List, Union

"""
Augmented Tools Module
----------------------
This module exposes **task-oriented** helper functions that an autonomous agent
can invoke to retrieve information from the augmented finance database created
by `synthetic_db_generator_augmented.py`.

The abstraction layer forces the agent to reason through *multiple* tool calls
(e.g., retrieve individual metrics  ➜  derive net rental expense  ➜  compute the
percentage variation  ➜  format the answer) instead of giving direct SQL access
or a one-shot function that returns the final number.

Some additional tools are deliberately included as *distractors* – they return
information that is *not* required to answer the target question but look
plausible.
"""

_DB_PATH = "synthetic_finance.db"  # default path used by the generator


# ---------------------------------------------------------------------------
# Internal helper (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Union[int, float, None]:
    """Low-level helper that executes a SQL returning a single scalar."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def _query_rows(sql: str, params: tuple = ()) -> List[tuple]:
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------


def get_metric_amount(metric: str, year: int, currency: str = "USD") -> int:
    """Return the *amount* (in thousands) for the given `metric` and `year`.

    Parameters
    ----------
    metric : str
        Metric name exactly as stored in the DB (e.g., ``"gross_rental_expense"``).
    year : int
        Fiscal year.
    currency : str, default "USD"
        Currency code – values in other currencies are ignored.
    """
    sql = (
        "SELECT amount FROM metrics "
        "WHERE metric = ? AND year = ? AND currency = ? LIMIT 1;"
    )
    value = _query_single_value(sql, (metric, year, currency))
    if value is None:
        raise ValueError(f"No data for metric={metric}, year={year}, currency={currency}")
    return int(value)


def calculate_net_rental_expense(year: int) -> int:
    """Compute *net* rental expense for the specified year.

    Definition
    ----------
    net_rental_expense = gross_rental_expense – sublease_income
    """
    gross = get_metric_amount("gross_rental_expense", year)
    sublease = get_metric_amount("sublease_income", year)
    return gross - sublease


def list_metrics_for_year(year: int) -> List[str]:
    """Distractor helper that lists all metric names available for the year."""
    sql = "SELECT DISTINCT metric FROM metrics WHERE year = ?;"
    rows = _query_rows(sql, (year,))
    return [r[0] for r in rows]


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change (new − old) / old × 100."""
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero")
    return (new_value - old_value) / old_value * 100.0


def format_percentage(value: float, decimals: int = 0) -> str:
    """Return a nicely formatted percentage string with sign and % symbol."""
    rounded = round(value, decimals)
    # Treat -0.0 the same as +0.0
    if rounded == 0:
        rounded = abs(rounded)
    sign = "" if rounded < 0 else "+" if rounded > 0 else ""
    if decimals == 0:
        rounded = int(rounded)
    return f"{sign}{rounded}%"


# Additional (noise) tool ----------------------------------------------------

def get_random_expense(year: int) -> int:
    """Return a random expense figure for the given year (pure distraction)."""
    import random

    metrics = list_metrics_for_year(year)
    metric_name = random.choice(metrics)
    amount = get_metric_amount(metric_name, year)
    return amount
