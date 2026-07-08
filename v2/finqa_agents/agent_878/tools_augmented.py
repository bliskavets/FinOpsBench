import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Locate the augmented SQLite DB that was produced by
# ``synthetic_db_generator_augmented.py``
# -----------------------------------------------------------------------------
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(THIS_DIR, "synthetic_finance.db")


# -----------------------------------------------------------------------------
# Internal helper – NOT exposed as a tool
# -----------------------------------------------------------------------------

def _get_connection(db_path: str = DEFAULT_DB_PATH):
    """Return a *read-only* connection to the SQLite database (immutable mode)."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(
            f"The SQLite database was not found at {db_path}. Have you run the "
            "augmented DB generator?"
        )
    uri = f"file:{db_path}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# -----------------------------------------------------------------------------
# Public tools available to an agent
# -----------------------------------------------------------------------------


def list_expense_categories() -> List[str]:
    """Return *all* distinct expense category names that exist in the DB."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT name FROM expense_categories ORDER BY name ASC")
        return [row[0] for row in cur.fetchall()]


def get_category_id(category_name: str) -> int:
    """Return the primary-key ID associated with ``category_name``.

    Raises
    ------
    ValueError
        If the category cannot be found.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT category_id FROM expense_categories WHERE name = ?", (category_name,)
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Unknown expense category: {category_name}")
    return row[0]


def get_recent_years_for_category(category_name: str, limit: int = 3) -> List[int]:
    """Return the most-recent fiscal years for which totals exist for ``category_name``.

    Parameters
    ----------
    category_name : str
        The human-readable expense category (e.g. "Advertising Costs").
    limit : int, optional (default=3)
        How many years to return (descending order).
    """
    cat_id = get_category_id(category_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year
            FROM   yearly_expenses
            WHERE  category_id = ?
            ORDER  BY year DESC
            LIMIT  ?
            """,
            (cat_id, limit),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_yearly_expense(category_name: str, year: int) -> int:
    """Return the yearly total (in millions) for ``category_name`` in ``year``.

    This tool abstracts away the category-ID lookup so the agent can use
    descriptive names directly.
    """
    cat_id = get_category_id(category_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions
            FROM   yearly_expenses
            WHERE  year = ? AND category_id = ?
            """,
            (year, cat_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data for category '{category_name}' in fiscal year {year}."
        )
    return row[0]


def get_quarterly_expense(year: int, quarter: int, category_name: str) -> int:
    """Return the amount (in millions) spent in a *specific* quarter.

    This function is **not** required to solve the task but can act as a
    distraction for less disciplined agents.
    """
    if quarter not in (1, 2, 3, 4):
        raise ValueError("quarter must be 1, 2, 3, or 4")

    cat_id = get_category_id(category_name)
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT qe.amount_millions
            FROM   quarters q
            JOIN   quarterly_expenses qe USING (quarter_id)
            WHERE  q.year = ? AND q.quarter = ? AND qe.category_id = ?
            """,
            (year, quarter, cat_id),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Quarterly data not available for {category_name}, FY {year} Q{quarter}."
        )
    return row[0]


def calculate_average(values: List[float]) -> float:
    """Return the arithmetic mean of ``values``.

    Raises
    ------
    ValueError
        If ``values`` is empty.
    """
    if not values:
        raise ValueError("Cannot compute average of empty list.")
    return sum(values) / len(values)


def round_to_nearest_25(value: float) -> int:
    """Round the numeric input to the nearest *25* (millions)."""
    lower = 25 * (value // 25)
    upper = lower + 25
    # half-up strategy
    if abs(value - lower) <= abs(value - upper):
        return int(lower)
    return int(upper)
