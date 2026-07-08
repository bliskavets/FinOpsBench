import os
import sqlite3
from typing import List, Tuple

"""
This module exposes a richer – and slightly more confusing – set of tools
that operate on the augmented synthetic finance database created by
`synthetic_db_generator_augmented.py`.

Each public function is meant to be callable by an LLM agent via the
`smolagents` Tool abstraction.  The tools purposefully vary in the amount
of information they return so that an agent must choose and combine them
wisely to arrive at the final answer.

The **core facts** needed to solve the task – the number of `outpatient
medical` properties that are *included* in the 2016 consolidated
portfolio and the overall property total for 2016 – can be recovered by
invoking (at minimum) the following chain:

1. `search_property_types("outpatient")` → obtain the exact canonical
   category name.
2. `count_included_properties(<category>, year=2016)` → get the numerator.
3. `total_included_properties(year=2016)` → get the denominator.

The remaining utilities are distractors or helpers that provide partial
views of the data.
"""

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

# ---------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------

def _get_connection():
    """Open the SQLite database in read-only, immutable mode."""
    uri = f"file:{_DB_PATH}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------

def list_property_types() -> List[str]:
    """Return the full list of property type names that exist in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM property_types ORDER BY name COLLATE NOCASE")
        return [row[0] for row in cur.fetchall()]


def search_property_types(keyword: str) -> List[str]:
    """Return property type names that *contain* the given keyword (case-insensitive).

    Useful when the caller is unsure of the exact canonical label.
    """
    pattern = f"%{keyword.lower()}%"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT name
            FROM property_types
            WHERE lower(name) LIKE ?
            ORDER BY name COLLATE NOCASE
            """,
            (pattern,),
        )
        return [row[0] for row in cur.fetchall()]


def count_included_properties(property_type: str, year: int = 2016) -> int:
    """Return the number of *included* properties for the specified type and year."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*)
            FROM properties AS p
            JOIN property_types AS t ON p.type_id = t.id
            JOIN portfolio_membership AS m ON m.property_id = p.id
            WHERE t.name = ?
              AND m.year = ?
              AND m.included = 1
            """,
            (property_type, year),
        )
        (cnt,) = cur.fetchone()
        return int(cnt)


def total_included_properties(year: int = 2016) -> int:
    """Return the total number of properties that are **included** in the
    consolidated portfolio for a given year (across *all* property types)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*)
            FROM portfolio_membership
            WHERE year = ? AND included = 1
            """,
            (year,),
        )
        (cnt,) = cur.fetchone()
        return int(cnt)

# ---------------------------------------------------------------------
# Additional (mostly distracting) helpers
# ---------------------------------------------------------------------

def count_all_properties_for_type(property_type: str) -> int:
    """Return the *total* number of rows in `properties` that are of the given
    type, regardless of portfolio inclusion or year.  This is **not** the
    metric needed to answer our main question but may look tempting."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COUNT(*)
            FROM properties AS p
            JOIN property_types AS t ON p.type_id = t.id
            WHERE t.name = ?
            """,
            (property_type,),
        )
        (cnt,) = cur.fetchone()
        return int(cnt)


def acquisition_year_histogram(property_type: str) -> List[Tuple[int, int]]:
    """Return a histogram of acquisition years for the given property type.

    Each tuple is `(acquisition_year, count)` sorted by year ascending.
    Purely a noise-producing helper – irrelevant for the primary task.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT acquisition_year, COUNT(*)
            FROM properties AS p
            JOIN property_types AS t ON p.type_id = t.id
            WHERE t.name = ?
            GROUP BY acquisition_year
            ORDER BY acquisition_year
            """,
            (property_type,),
        )
        return [(int(year), int(cnt)) for year, cnt in cur.fetchall()]