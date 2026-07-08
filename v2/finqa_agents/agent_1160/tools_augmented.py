import sqlite3
from typing import List, Dict, Tuple, Any

# -----------------------------------------------------------------------------
#  tools_augmented.py  —  Abstractions on top of the augmented synthetic DB
# -----------------------------------------------------------------------------
#  These helpers allow a reasoning agent to retrieve specific slices of data
#  without exposing raw SQL.  Some helpers are essential for answering questions
#  about junior-subordinated debt; others are merely contextual noise.
# -----------------------------------------------------------------------------

DB_PATH = "synthetic_finance.db"  # Default location used by both generators

# ------------------------------
# Internal helper functions
# ------------------------------

def _fetch_one(query: str, params: Tuple[Any, ...] = ()) -> Tuple:
    """Execute a SELECT expected to return exactly one row (or None)."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple[Any, ...] = ()) -> List[Tuple]:
    """Execute a SELECT returning multiple rows."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ------------------------------
# Public-facing tools
# ------------------------------

def list_all_debt_categories() -> List[str]:
    """Return all available debt category names sorted alphabetically."""
    rows = _fetch_all("SELECT name FROM debt_categories ORDER BY name ASC")
    return [row[0] for row in rows]


def list_available_years() -> List[int]:
    """Return every calendar year for which at least one debt record exists."""
    rows = _fetch_all(
        """
        SELECT DISTINCT fp.year
        FROM financial_periods fp
        JOIN debt_amounts da ON da.period_id = fp.id
        ORDER BY fp.year ASC
        """
    )
    return [row[0] for row in rows]


def get_debt_amount(category_name: str, year: int) -> int:
    """Return the debt amount (in millions) for a given category/year.

    Raises
    ------
    ValueError
        If the (category, year) pair does not exist in the database.
    """
    row = _fetch_one(
        """
        SELECT da.amount_million
        FROM debt_amounts da
        JOIN debt_categories dc ON dc.id = da.category_id
        JOIN financial_periods fp ON fp.id = da.period_id
        WHERE dc.name = ? AND fp.year = ?
        """,
        (category_name, year),
    )
    if row is None:
        raise ValueError(f"No record for category '{category_name}' in year {year}.")
    return row[0]


def get_debt_amounts_for_category(category_name: str) -> List[Dict[str, int]]:
    """Return a chronological list of debt amounts for the specified category."""
    rows = _fetch_all(
        """
        SELECT fp.year, da.amount_million
        FROM debt_amounts da
        JOIN debt_categories dc ON dc.id = da.category_id
        JOIN financial_periods fp ON fp.id = da.period_id
        WHERE dc.name = ?
        ORDER BY fp.year ASC
        """,
        (category_name,),
    )
    return [
        {"year": row[0], "amount_million": row[1]} for row in rows
    ]


def get_top_n_categories_by_year(year: int, n: int = 3) -> List[Dict[str, Any]]:
    """Return the *n* largest debt categories for a given year (irrelevant but realistic)."""
    rows = _fetch_all(
        """
        SELECT dc.name, da.amount_million
        FROM debt_amounts da
        JOIN debt_categories dc ON dc.id = da.category_id
        JOIN financial_periods fp ON fp.id = da.period_id
        WHERE fp.year = ?
        ORDER BY da.amount_million DESC
        LIMIT ?
        """,
        (year, n),
    )
    return [{"category": row[0], "amount_million": row[1]} for row in rows]


def get_debt_note(category_name: str) -> str:
    """Return a descriptive note for the requested category (noise-heavy)."""
    row = _fetch_one(
        """
        SELECT note_text
        FROM debt_notes dn
        JOIN debt_categories dc ON dc.id = dn.category_id
        WHERE dc.name = ?
        """,
        (category_name,),
    )
    return row[0] if row else ""

# Re-export list for explicitness
__all__ = [
    "list_all_debt_categories",
    "list_available_years",
    "get_debt_amount",
    "get_debt_amounts_for_category",
    "get_top_n_categories_by_year",
    "get_debt_note",
]
