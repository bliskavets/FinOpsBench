"""tools.py

Abstractions that sit **on top** of the SQLite database created by
`synthetic_db_generator.py`.  These functions purposefully expose only the
information a reasoning agent *should* be able to query.  Direct SQL access is
not permitted; instead, each helper performs the query internally and returns
clean Python values.

Only a handful of tools are provided because they are sufficient (yet not
trivial) to compute the answer to the benchmark question:
    "In 2018 what was the net discretionary company contribution after the
    participant forfeitures?"

Design considerations
---------------------
* We expose the two *building-block* values—discretionary contribution and
  participant forfeitures—so that an agent must combine them to obtain the net
  figure (≥ two hops).
* An additional helper `list_available_years` offers potentially distracting
  information that is **not** required for the correct answer, introducing a
  trap for less disciplined agents.

All functions raise `ValueError` if the requested year is not present in the
underlying table, keeping error semantics simple and predictable for the
agent.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_DB_PATH_DEFAULT = Path(os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db"))


def _fetch_single_value(query: str, params: tuple, db_path: Optional[Path] = None) -> float:
    """Execute *query* expecting exactly **one** row/column and return the float
    value.  Raise `ValueError` if no row is found.
    """

    db_path = db_path or _DB_PATH_DEFAULT

    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"SQLite file not found at '{db_path}'. Did you run the DB generator?"
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()

    if row is None:
        raise ValueError("Requested data unavailable for the given parameters")

    return float(row[0])


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_discretionary_company_contribution(year: int) -> float:
    """Return the **discretionary company contribution** (in millions) for the
    specified *year*.

    Example usage (not to be included in prompts):
        contrib_2018 = get_discretionary_company_contribution(2018)
    """

    query = (
        "SELECT discretionary_contribution FROM savings_plan_expenses WHERE year = ?;"
    )
    return _fetch_single_value(query, (year,))


def get_participant_forfeitures(year: int) -> float:
    """Return the **participant forfeitures** (in millions) for the specified
    *year*.  The disclosure uses forfeitures to offset discretionary
    contributions.
    """

    query = "SELECT participant_forfeitures FROM savings_plan_expenses WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def list_available_years() -> List[int]:
    """Return a sorted list of fiscal years currently stored in the database.

    This function is *not* needed to solve the benchmark question but is useful
    for exploratory agents.
    """

    db_path = _DB_PATH_DEFAULT
    if not db_path.exists():
        raise FileNotFoundError(
            f"SQLite file not found at '{db_path}'. Did you run the DB generator?"
        )

    with sqlite3.connect(db_path) as conn:
        cur = conn.execute("SELECT year FROM savings_plan_expenses ORDER BY year;")
        years = [int(row[0]) for row in cur.fetchall()]

    return years


# ---------------------------------------------------------------------------
# Re-export list for agent tooling frameworks
# ---------------------------------------------------------------------------

__all__ = [
    "get_discretionary_company_contribution",
    "get_participant_forfeitures",
    "list_available_years",
]
