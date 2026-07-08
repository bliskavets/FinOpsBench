"""tools_augmented.py
Extended toolset operating on the augmented synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

The goal is to give an agent several small-granularity tools that have to be
combined in a multi-hop fashion in order to arrive at the requested answer.
Some tools expose genuinely useful abstractions, while others provide potential
rabbit holes / distractions.
"""

from __future__ import annotations

import sqlite3
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Internal helpers – *not* exported via __all__ so that an agent cannot call
# them directly.  They are used by the public tool functions only.
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default file name used by the generators


def _get_ro_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic DB."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ---------------------------------------------------------------------------
#  PUBLIC TOOLS
# ---------------------------------------------------------------------------


def list_all_metric_codes() -> List[str]:
    """
    Return a list of *all* metric codes available in the database.  This is a
    discovery helper that an agent may call first when it has zero knowledge of
    which metrics are stored.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT metric_code FROM metrics ORDER BY metric_code;")
        return [row[0] for row in cur.fetchall()]


def get_metric_id_by_code(metric_code: str) -> int:
    """
    Translate a short `metric_code` (e.g. "pension_expense_including_special_items")
    into its internal numeric `metric_id` that is used as a foreign-key in other
    tables.
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT metric_id
              FROM metrics
             WHERE metric_code = ?
            """,
            (metric_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric code '{metric_code}' not found in DB.")
        return int(row[0])


def get_metric_description(metric_code: str) -> str:
    """Return the human-readable description of the specified metric code."""
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT description FROM metrics WHERE metric_code = ?;",
            (metric_code,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Metric code '{metric_code}' not found.")
        return str(row[0])


# ----------------  YEARLY VALUES – THE MAIN DATA ACCESS API  ----------------


def fetch_yearly_value(metric_id: int, year: int) -> float:
    """
    Fetch the *yearly* value of the specified metric for the given fiscal year.

    Parameters
    ----------
    metric_id : int
        The internal ID retrieved via `get_metric_id_by_code`.
    year : int
        The fiscal year of interest (e.g. 2019).
    """
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
              FROM yearly_financials
             WHERE metric_id = ? AND year = ?
            """,
            (metric_id, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No yearly value stored for metric_id={metric_id} in year={year}."
            )
        return float(row[0])


# ----------------  QUARTERLY VALUES – A POTENTIAL DISTRACTION  --------------


def fetch_quarterly_value(metric_code: str, year: int, quarter: int) -> float:
    """
    Return the *quarterly* value for a given metric, year and quarter.  While
    perfectly valid, this function is **not** required to compute the decrease
    asked in the question – it exists mainly to increase the tool surface.
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("Quarter must be 1, 2, 3 or 4.")

    metric_id = get_metric_id_by_code(metric_code)
    with _get_ro_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value
              FROM quarterly_financials
             WHERE metric_id = ? AND year = ? AND quarter = ?
            """,
            (metric_id, year, quarter),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No quarterly value for metric '{metric_code}' year={year} Q{quarter}."
            )
        return float(row[0])


# ---------------  SIMPLE ARITHMETIC / UTILITY TOOLS  ------------------------


def compute_decrease(prior_year_amount: float, later_year_amount: float) -> float:
    """
    Compute the *decrease* between two amounts ( "prior – later" ) and round the
    result to one decimal place, mirroring typical financial-statement
    precision.
    """
    return round(prior_year_amount - later_year_amount, 1)


def compute_percentage_change(prior_year_amount: float, later_year_amount: float) -> float:
    """
    Returns the percentage change from `prior_year_amount` to `later_year_amount`.
    A positive number means an increase; negative means a decrease.
    This is a **supplementary** helper and *not* required for the main answer.
    """
    if prior_year_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change – divisor is zero.")
    return round(((later_year_amount - prior_year_amount) / prior_year_amount) * 100.0, 2)


# ---------------------------------------------------------------------------
# Exported symbol list – controls what an agent can `from tools_augmented import *`
# ---------------------------------------------------------------------------

__all__ = [
    # discovery helpers
    "list_all_metric_codes",
    "get_metric_id_by_code",
    "get_metric_description",
    # data fetchers
    "fetch_yearly_value",
    "fetch_quarterly_value",
    # arithmetic helpers
    "compute_decrease",
    "compute_percentage_change",
]