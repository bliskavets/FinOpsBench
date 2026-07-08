import sqlite3
from typing import List, Tuple, Dict, Optional

"""
Augmented toolset that operates on the *augmented* version of the
synthetic finance database produced by `synthetic_db_generator_augmented.py`.
All monetary amounts stored in the DB are in *thousands* of U.S. dollars
unless otherwise noted.  Most high-level helpers therefore return values in
thousands; dedicated conversion helpers are provided so that an agent (or a
non-agentic solver) must perform an explicit conversion step before computing
ratios expressed in millions.
"""

DB_PATH = "synthetic_finance.db"

###############################################################################
# Private, low-level helpers                                                   #
###############################################################################

def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility: run a SELECT statement and return *all* rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _fetch_one(query: str, params: Tuple = ()) -> Optional[float]:
    """Utility: run a SELECT that should yield a single scalar cell."""
    rows = _fetch_all(query, params)
    if not rows:
        return None
    return rows[0][0]

###############################################################################
# Public tools (the agent will see only these docstrings & signatures)         #
###############################################################################

def list_expense_categories() -> List[str]:
    """Return the names of all personal-injury expense categories."""
    rows = _fetch_all("SELECT name FROM expense_categories ORDER BY id;")
    return [r[0] for r in rows]


def get_personal_injury_expense_components(year: int) -> List[Tuple[str, float]]:
    """
    Retrieve *all* personal-injury expense components for *year*.

    Returns
    -------
    list of (category_name, amount_thousands)
        Each amount is stored in *thousands* of USD, exactly as recorded in
        the database.  To express the value in millions, the caller must
        divide by 1_000 or use `thousands_to_millions()`.
    """
    query = (
        """
        SELECT ec.name, pie.amount_thousands
          FROM personal_injury_expense_line_items  AS pie
          JOIN expense_categories                  AS ec  ON ec.id = pie.category_id
         WHERE pie.year = ?;
        """
    )
    return _fetch_all(query, (year,))


def get_personal_injury_liability_components(year: int) -> List[Tuple[str, float]]:
    """
    Retrieve the breakdown of accrued personal-injury liabilities for *year*.

    Returns (category_name, amount_thousands).
    """
    query = (
        """
        SELECT lc.name, pil.amount_thousands
          FROM personal_injury_liability_components AS pil
          JOIN liability_categories                 AS lc  ON lc.id = pil.category_id
         WHERE pil.year = ?;
        """
    )
    return _fetch_all(query, (year,))


def sum_amounts(components: List[Tuple[str, float]]) -> float:
    """Sum the *amount_thousands* column of the component list (ignoring names)."""
    return round(sum(amount for _cat, amount in components), 2)


def thousands_to_millions(amount_thousands: float, decimals: int = 3) -> float:
    """Convert a monetary amount expressed in thousands ↦ millions of USD."""
    result = amount_thousands / 1_000.0
    return round(result, decimals)


def get_depreciation_expense(year: int) -> float:
    """Return the (irrelevant) depreciation expense for *year* in millions."""
    q = "SELECT amount_musd FROM depreciation_expenses WHERE year = ?;"
    val = _fetch_one(q, (year,))
    if val is None:
        raise ValueError(f"No depreciation expense recorded for {year}.")
    return float(val)


def get_environmental_reserve(year: int) -> float:
    """Fetch the year-end environmental reserve balance (in millions)."""
    q = "SELECT reserve_musd FROM environmental_reserve_balance WHERE year = ?;"
    val = _fetch_one(q, (year,))
    if val is None:
        raise ValueError(f"No environmental reserve recorded for {year}.")
    return float(val)


def compute_ratio(numerator: float, denominator: float, decimals: int = 2) -> float:
    """Return `numerator / denominator` rounded to *decimals* places."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero while computing ratio.")
    return round(numerator / denominator, decimals)
