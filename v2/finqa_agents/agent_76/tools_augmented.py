"""tools_augmented.py
A richer set of tools that sit on top of the *augmented* synthetic_finance.db
created by `synthetic_db_generator_augmented.py`.

The tools are intentionally more granular than strictly necessary so that an
agent has to perform several hops (discover recurring categories → pull each
amount → aggregate → compute the % change).

Only high-level, human-readable functions are exposed; the raw SQLite
connection remains private.
"""
from __future__ import annotations

import random
import sqlite3
from pathlib import Path
from typing import List

# Location of the augmented DB – the path is relative to the CWD in which the
# evaluation harness executes all scripts.
DB_PATH = Path("synthetic_finance.db")

############################
# Internal helper (private)#
############################

def _get_connection() -> sqlite3.Connection:  # noqa: D401 (imperative mood ok)
    """Return a read-only SQLite connection (PRIVATE – *not* a tool)."""
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

#############################
# Tools available to agent  #
#############################

def list_recurring_category_names() -> List[str]:
    """Return the names of all *recurring* capital-expenditure categories."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM categories WHERE is_recurring = 1 ORDER BY name"
        )
        return [row[0] for row in cur.fetchall()]


def list_nonrecurring_category_names() -> List[str]:
    """Return the names of all *non-recurring* expenditure categories.

    Mostly a distraction – unlikely to be useful for the task at hand.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT name FROM categories WHERE is_recurring = 0 ORDER BY name"
        )
        return [row[0] for row in cur.fetchall()]


def get_category_expenditure(category_name: str, year: int) -> int:
    """Return the amount (in thousands of dollars) spent for a given category & year.

    Parameters
    ----------
    category_name : str
        Must match exactly a value returned by `list_recurring_category_names` or
        `list_nonrecurring_category_names`.
    year : int
        Calendar year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT e.amount
            FROM expenditures e
            JOIN categories c ON c.id = e.category_id
            WHERE c.name = ? AND e.year = ?
            """,
            (category_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No expenditure record for category '{category_name}' in {year}."
            )
        return row[0]


def sum_amounts(amounts: List[int]) -> int:
    """Return the arithmetic sum of a list of numeric amounts."""
    return int(sum(amounts))


def calculate_percentage_change(old_value: int | float, new_value: int | float) -> str:
    """Compute and format the percent change from *old_value* to *new_value*.

    Edge-cases (e.g. division by zero) are guarded against via `ValueError`.
    """
    if old_value == 0:
        raise ValueError("old_value cannot be zero when computing percentage change")
    pct = (new_value - old_value) / old_value * 100
    return f"{pct:.1f}%"

#################
# Extra decoys  #
#################

def random_nonrecurring_category() -> str:
    """Return the name of a random non-recurring category.

    Unlikely to be helpful, but present to enlarge the action space.
    """
    nonrec = list_nonrecurring_category_names()
    if not nonrec:
        raise RuntimeError("DB does not contain non-recurring categories (sanity check)")
    return random.choice(nonrec)
