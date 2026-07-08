import sqlite3
from typing import List, Dict

# Default location for the database.  The test harness will make sure the DB exists
# at this relative path before importing the tools.
DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Helper — internal connection context manager
# -----------------------------------------------------------------------------
class _DB:
    """Light-weight context manager that yields a cursor and
    automatically commits & closes the connection afterwards."""

    def __enter__(self):
        self.conn = sqlite3.connect(DB_PATH)
        self.cur = self.conn.cursor()
        return self.cur

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            self.conn.commit()
        self.conn.close()

# -----------------------------------------------------------------------------
# Tool 1 – Discover the high-level adjustment categories
# -----------------------------------------------------------------------------

def list_adjustment_categories() -> List[Dict]:
    """Return all available adjustment categories.

    Output format: a list of dictionaries, each with keys:
        - id   (int)  : primary-key of the category
        - name (str)  : human-readable category name
    """
    with _DB() as cur:
        cur.execute("SELECT id, name FROM adjustment_categories")
        rows = cur.fetchall()
    return [{"id": r[0], "name": r[1]} for r in rows]

# -----------------------------------------------------------------------------
# Tool 2 – Enumerate adjustments that belong to a specific category
# -----------------------------------------------------------------------------

def list_adjustments_in_category(category_id: int) -> List[Dict]:
    """Given a category *id*, return all adjustments that fall under it.

    Output: list of dicts with keys
        - id          : adjustment id
        - description : textual description
    """
    with _DB() as cur:
        cur.execute(
            """
            SELECT id, description
            FROM adjustments
            WHERE category_id = ?
            """,
            (category_id,),
        )
        rows = cur.fetchall()
    return [{"id": r[0], "description": r[1]} for r in rows]

# -----------------------------------------------------------------------------
# Tool 3 – Retrieve the numeric amount for a specific adjustment & year
# -----------------------------------------------------------------------------

def get_adjustment_amount_by_year(adjustment_id: int, fiscal_year: int) -> int:
    """Return the *amount_millions* for the given (adjustment, year) pair.

    Args:
        adjustment_id (int): id obtained from *list_adjustments_in_category*
        fiscal_year   (int): year of interest (e.g., 2013)

    Returns:
        int: The adjustment amount in millions.  Raises *ValueError* if the
             combination cannot be found.
    """
    with _DB() as cur:
        cur.execute(
            """
            SELECT amount_millions
            FROM adjustment_amounts
            WHERE adjustment_id = ? AND fiscal_year = ?
            """,
            (adjustment_id, fiscal_year),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No amount found for adjustment_id={adjustment_id} in year {fiscal_year}"
        )
    return row[0]

# -----------------------------------------------------------------------------
# Tool 4 – Utility: arithmetic sum of a list of integers
# -----------------------------------------------------------------------------

def sum_numbers(numbers: List[int]) -> int:
    """Return the arithmetic sum of *numbers*.

    This trivial helper is intentionally exposed as a tool so that the agent
    must chain an extra step to arrive at the final answer.
    """
    return sum(numbers)

# -----------------------------------------------------------------------------
# Public re-exports
# -----------------------------------------------------------------------------
__all__ = [
    "list_adjustment_categories",
    "list_adjustments_in_category",
    "get_adjustment_amount_by_year",
    "sum_numbers",
]