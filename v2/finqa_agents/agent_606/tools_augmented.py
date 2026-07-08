"""tools_augmented.py

Abstraction layer over the *augmented* synthetic database constructed by
`synthetic_db_generator_augmented.py`.

For the augmented schema, the path to the factual numbers requires several
steps:
  1. Identify the category-id for the textual label "Noninterest Income".
  2. Fetch the financial value (billions) for the required fiscal years using
     that category-id.
  3. Compute the arithmetic average.

The module purposely provides granular tools so that an agent has to perform
multiple hops.  Several auxiliary / distracting tools are exposed as well –
these are **not** required to arrive at the correct solution but may entice a
less robust agent down rabbit holes.
"""

import sqlite3
from functools import wraps
from typing import List, Dict, Any
import random

_DB_PATH = "synthetic_finance.db"  # produced by the augmented DB generator


# ---------------------------------------------------------------------------
# Internal helper – connection handling decorator
# ---------------------------------------------------------------------------

def _with_connection(func):
    """Open a fresh read-only SQLite connection for the wrapped call."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(_DB_PATH)
        try:
            conn.row_factory = sqlite3.Row
            result = func(conn, *args, **kwargs)
        finally:
            conn.close()
        return result

    return wrapper


# ---------------------------------------------------------------------------
# Primary retrieval tools (needed for the *correct* reasoning trajectory)
# ---------------------------------------------------------------------------

@_with_connection
def get_category_id_by_name(conn: sqlite3.Connection, name: str) -> int:
    """Return the *category_id* for a given textual category *name*.

    Example: get_category_id_by_name("Noninterest Income") –> 4 (depending on
    the DB contents).
    """

    cur = conn.execute("SELECT category_id FROM categories WHERE name = ?;", (name,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{name}' not found in database")
    return row["category_id"]


@_with_connection
def get_value_for_year_and_category(conn: sqlite3.Connection, year: int, category_id: int) -> float:
    """Fetch the *value_billion* for the specified *year* and *category_id*."""

    cur = conn.execute(
        """
        SELECT value_billion
        FROM financials
        WHERE year = ? AND category_id = ?;
        """,
        (year, category_id),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No financial record for year {year} & category_id {category_id}")
    return row["value_billion"]


def average_two_numbers(first: float, second: float) -> float:
    """Return the arithmetic mean of *first* and *second*."""

    return (first + second) / 2.0


# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

@_with_connection
def list_available_categories(conn: sqlite3.Connection) -> List[str]:
    """Return a list with the textual names of all categories in the DB."""

    cur = conn.execute("SELECT name FROM categories ORDER BY name;")
    return [row["name"] for row in cur.fetchall()]


@_with_connection
def get_interest_income(conn: sqlite3.Connection, year: int) -> float:
    """Return *Interest Income* for the given year (irrelevant to the task)."""

    cat_id = get_category_id_by_name("Interest Income")
    return get_value_for_year_and_category(year, cat_id)


@_with_connection
def get_random_footnote(conn: sqlite3.Connection, year: int) -> str:
    """Return one random footnote for *year* (pure noise)."""

    cur = conn.execute("SELECT text FROM footnotes WHERE year = ?;", (year,))
    rows = [row["text"] for row in cur.fetchall()]
    if not rows:
        return "No footnotes for the requested year."
    return random.choice(rows)


# The __all__ list helps static analysers & makes explicit what a planning
# agent can import.
__all__ = [
    "get_category_id_by_name",
    "get_value_for_year_and_category",
    "average_two_numbers",
    "list_available_categories",
    "get_interest_income",
    "get_random_footnote",
]