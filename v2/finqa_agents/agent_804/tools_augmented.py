"""
Tools – Augmented Edition
=========================
These helper functions operate on the richer `synthetic_finance.db` that is
created by `synthetic_db_generator_augmented.py`.

The objective is two-fold:
(1) keep *enough* abstraction so the language-model agent does **not** touch
    raw SQL, yet …
(2) expose a larger surface area than strictly necessary so that tool
    selection / chaining becomes a harder reasoning task.

All public functions are meant to be callable by the agent.  Every function is
side-effect free and opens its own read-only SQLite connection so calls are
independent of one another.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Low-level helper – NOT exported in __all__
# ---------------------------------------------------------------------------

_DB_PATH = Path("synthetic_finance.db").as_posix()


def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility that executes `query` with `params` and returns the fetched rows.
    Connections are opened read-only (URI mode) and closed immediately.
    """
    # URI format with immutable flag prevents accidental writes
    conn = sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are visible to the agent
# ---------------------------------------------------------------------------
__all__: List[str] = [
    # discovery helpers
    "list_debt_categories",
    "get_period_metadata",
    "get_periods_for_year_range",
    "get_special_period_label_after_year",
    # numeric helpers
    "fetch_debt_amount",
    "sum_numbers",
    "add",
    "subtract",
]


# ----- Discovery helpers ----------------------------------------------------

def list_debt_categories() -> List[str]:
    """Return the names of all debt categories available in the database."""
    rows = _run_query("SELECT name FROM debt_types ORDER BY name;")
    return [r[0] for r in rows]


def get_period_metadata(label: str) -> Dict:
    """Return a dictionary with the metadata for a period label.

    Keys included:
        label, start_year, end_year, is_aggregate (bool)
    """
    rows = _run_query(
        """
        SELECT label, start_year, end_year, is_aggregate
          FROM periods
         WHERE label = ?;
        """,
        (label,),
    )
    if not rows:
        raise ValueError(f"Unknown period label: {label}")
    lbl, start, end, agg = rows[0]
    return {
        "label": lbl,
        "start_year": start,
        "end_year": end,
        "is_aggregate": bool(agg),
    }


def get_periods_for_year_range(start_year: int, end_year: int) -> List[str]:
    """Return all *non-aggregate* period labels whose *start_year* lies between
    the inclusive range [`start_year`, `end_year`].  Results are sorted by
    start_year ascending so that 2012 … 2016 come back in chronological order.
    """
    rows = _run_query(
        """
        SELECT label
          FROM periods
         WHERE is_aggregate = 0
           AND start_year BETWEEN ? AND ?
         ORDER BY start_year ASC;
        """,
        (start_year, end_year),
    )
    return [r[0] for r in rows]


def get_special_period_label_after_year(year: int) -> str:
    """Return the period label that begins one year after `year` and has an
    *open-ended* end_year (i.e. `end_year` IS NULL).  For the current data set
    this resolves to the string "thereafter" when `year` == 2016.
    """
    rows = _run_query(
        """
        SELECT label
          FROM periods
         WHERE start_year = ?
           AND end_year IS NULL
        LIMIT 1;
        """,
        (year + 1,),
    )
    if not rows:
        raise ValueError("No open-ended period found after year {year!r}.")
    return rows[0][0]


# ----- Numeric helpers ------------------------------------------------------

def fetch_debt_amount(debt_category: str, period_label: str) -> int:
    """Return the *amount* (integer, in dollars) for a given debt category and
    period label.  Raises ValueError if the combination does not exist.
    """
    rows = _run_query(
        """
        SELECT da.amount
          FROM debt_amounts da
          JOIN debt_types dt ON dt.id = da.debt_type_id
          JOIN periods     p ON p.id  = da.period_id
         WHERE dt.name  = ?
           AND p.label = ?;
        """,
        (debt_category, period_label),
    )
    if not rows:
        raise ValueError(
            f"No entry for debt category '{debt_category}' and period '{period_label}'."
        )
    return int(rows[0][0])


def sum_numbers(nums: List[int]) -> int:
    """Return the arithmetic sum of the integers in *nums*."""
    return sum(nums)


def add(a: int, b: int) -> int:
    """Return *a* + *b*.  Supplied for agents that want to build sums iteratively."""
    return a + b


def subtract(minuend: int, subtrahend: int) -> int:
    """Return *minuend* − *subtrahend*."""
    return minuend - subtrahend
