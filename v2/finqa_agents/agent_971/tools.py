import sqlite3
from typing import List, Tuple, Optional

_DEFAULT_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level internal helper (not exposed as a tool) --------------------------
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: Tuple, db_path: str = _DEFAULT_DB_PATH) -> Optional[Tuple]:
    """Execute a SELECT that is expected to return a single row."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        return cur.fetchone()


def _fetch_all(query: str, params: Tuple, db_path: str = _DEFAULT_DB_PATH) -> List[Tuple]:
    """Execute a SELECT that returns many rows."""
    with sqlite3.connect(db_path) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public tools --------------------------------------------------------------
# ---------------------------------------------------------------------------

def list_financing_categories(year: int) -> List[str]:
    """
    Return the list of all financing categories that have an entry for the
    specified year.  Example categories are "securities borrowed",
    "securities loaned", etc.
    """
    rows = _fetch_all(
        """
        SELECT DISTINCT category
        FROM collateralized_financings
        WHERE year = ?
        ORDER BY category
        """,
        (year,),
    )
    return [r[0] for r in rows]


def get_financing_amount(year: int, category: str) -> float:
    """
    Get the amount (in millions) that corresponds to a particular financing
    category for the given year.  The function will raise a ValueError if the
    combination does not exist.
    """
    row = _fetch_one(
        """
        SELECT amount_millions
        FROM collateralized_financings
        WHERE year = ? AND category = ?
        """,
        (year, category),
    )

    if row is None:
        raise ValueError(f"No data for year={year}, category='{category}'")

    return float(row[0])


def compute_ratio(numerator: float, denominator: float, decimal_places: int = 1) -> float:
    """
    Compute the ratio of two numbers and round it to the requested number of
    decimal places.  If *denominator* is zero, a ZeroDivisionError is raised.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero when computing ratio")
    return round(numerator / denominator, decimal_places)
