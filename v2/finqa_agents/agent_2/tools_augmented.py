import sqlite3
from typing import Dict, List, Optional, Tuple

"""
AUGMENTED TOOLKIT
-----------------
These helpers expose a *curated* subset of the underlying SQLite database
created by `synthetic_db_generator_augmented.py`.  Every public function is a
potential **tool call** for an autonomous agent.  Some tools provide data that
is **required** to answer the question, whereas others are merely *distractors*
that an incautious agent might waste time upon.

The correct chain-of-thought for recovering *total operating expenses* for a
particular year (2018 in our evaluation) could be:

1. Fetch the absolute amount spent on Fuel via `get_expense_amount_by_category`.
2. Fetch the *ratio* that Fuel represents of total expenses via
   `get_expense_ratio_to_total`.
3. Combine the two quantities locally:  total = fuel / (ratio / 100).

Alternative (shorter) paths exist – e.g. one could call
`get_total_operating_expense_summary` directly – but we intentionally include
multiple options so that the environment exercises tool-selection skills.
"""

_DB_PATH = "synthetic_finance.db"  # Must stay in-sync with the DB generator

###############################################################################
# Internal helpers (not exposed as tools)                                     #
###############################################################################

def _get_connection():
    """Return a *read-only* SQLite connection to the synthetic database."""
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


def _category_id(cur: sqlite3.Cursor, category_name: str) -> Optional[int]:
    row = cur.execute(
        "SELECT id FROM expense_categories WHERE name = ?", (category_name,)
    ).fetchone()
    return row[0] if row else None


###############################################################################
# Public tool functions                                                       #
###############################################################################

def list_years_with_available_data() -> List[int]:
    """Return a sorted list of years for which *any* data exists in the DB."""
    with _get_connection() as conn:
        rows = conn.execute("SELECT year FROM years ORDER BY year").fetchall()
        return [r[0] for r in rows]


def get_all_expense_categories() -> List[str]:
    """Return every expense category name (e.g. Fuel, Labour, …).

    Primarily a *distractor* tool – it is seldom required for targeted queries.
    """
    with _get_connection() as conn:
        rows = conn.execute("SELECT name FROM expense_categories ORDER BY id").fetchall()
        return [r[0] for r in rows]


def get_expense_amount_by_category(year: int, category_name: str) -> Optional[float]:
    """Return how much (in millions USD) was spent on a given *category* in a
    particular *year*.

    Example:
        >>> get_expense_amount_by_category(2018, "Fuel")
        9896.0
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cid = _category_id(cur, category_name)
        if cid is None:
            return None
        row = cur.execute(
            """
            SELECT amount_mil
            FROM   expenses
            WHERE  year = ? AND category_id = ?
            """,
            (year, cid),
        ).fetchone()
        return float(row[0]) if row else None


def get_total_operating_expense_summary(year: int) -> Optional[float]:
    """Return the pre-computed *total* operating expense for the year.

    NOTE: This is a *shortcut* tool – using it yields the answer in a single
    hop, but agents that lean too heavily on shortcuts may generalise poorly.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT total_operating_expense_mil FROM operating_expense_summary WHERE year = ?",
            (year,),
        ).fetchone()
        return float(row[0]) if row else None


def get_expense_ratio_to_total(year: int, category_name: str) -> Optional[float]:
    """Return what *percentage* of total operating expenses the specified
    category represents for the given year.

    For instance:
        >>> get_expense_ratio_to_total(2018, "Fuel")
        23.6
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        total_row = cur.execute(
            "SELECT total_operating_expense_mil FROM operating_expense_summary WHERE year = ?",
            (year,),
        ).fetchone()
        if not total_row:
            return None
        total = float(total_row[0])

        amount = get_expense_amount_by_category(year, category_name)
        if amount is None:
            return None

        return round((amount / total) * 100, 2)


def get_fuel_statistics(year: int) -> Optional[Tuple[int, float]]:
    """Return a tuple *(gallons_burned, average_price_per_gallon)* for `year`.

    While interesting in its own right, this information is *not* required for
    computing operating expenses, making it an intentional distraction.
    """
    with _get_connection() as conn:
        row = conn.execute(
            "SELECT gallons, avg_price_per_gallon_usd FROM fuel_stats WHERE year = ?",
            (year,),
        ).fetchone()
        return (int(row[0]), float(row[1])) if row else None


__all__ = [
    "list_years_with_available_data",
    "get_all_expense_categories",
    "get_expense_amount_by_category",
    "get_total_operating_expense_summary",
    "get_expense_ratio_to_total",
    "get_fuel_statistics",
]
