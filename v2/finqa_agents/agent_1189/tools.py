"""tools.py

A small collection of user-facing helper functions ("tools") that an agent
can invoke to reason about the scenario.

The agent should *not* access the SQLite database directly.  Instead, these
functions provide narrowly-scoped, well-documented capabilities that sit on

    synthetic_finance.db

created by ``synthetic_db_generator.py``.

The question we ultimately want to answer is:

    "Considering the years 2013 and 2012, what is the variation observed in
     the expected return on plan assets, in millions?"

To make the reasoning process multi-step, we deliberately split the workflow
into two atomic tool calls:

1. ``get_expected_return_on_plan_assets(year)`` – fetches the (possibly
   negative) expected return for a single year.
2. ``compute_absolute_difference(value_a, value_b)`` – computes the absolute
   difference between two integers.

With these two tools an agent must perform at least *two* hops to arrive at
its final answer (fetch each year separately, then compute the variation).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Internal utility
# ---------------------------------------------------------------------------
_DB_PATH = Path("synthetic_finance.db")


def _connect(db_path: Optional[Path] = None):
    """Return a context-managed SQLite connection to the synthetic DB."""
    path = Path(db_path) if db_path else _DB_PATH
    if not path.exists():
        raise FileNotFoundError(
            f"SQLite database not found at '{path}'. Did you run the generator?"
        )
    return sqlite3.connect(path)


# ---------------------------------------------------------------------------
# Public tools (these will be exposed to the agent)
# ---------------------------------------------------------------------------

def get_expected_return_on_plan_assets(year: int, *, db_path: Optional[str] = None) -> int:
    """Return the expected return on plan assets for the specified *year*.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2012, 2013).
    db_path : str | None, optional
        Path to the SQLite database.  If omitted, defaults to
        'synthetic_finance.db' in the current working directory.

    Returns
    -------
    int
        The expected return expressed in *millions*.  Values may be negative.
    """
    with _connect(Path(db_path) if db_path else None) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT expected_return_millions FROM pension_expected_returns WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No expected-return data found for year {year}.")
    return int(row[0])


def compute_absolute_difference(value_a: int, value_b: int) -> int:
    """Compute |value_a − value_b|.

    Designed as a separate tool so that an agent must orchestrate multiple
    calls: first retrieve individual year values, then compute the variation.
    """
    return abs(value_a - value_b)
