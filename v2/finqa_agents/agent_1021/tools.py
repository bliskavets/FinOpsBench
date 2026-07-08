import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"

# -----------------------------
# Helper (internal) connection
# -----------------------------

def _get_connection(db_path: str = DB_PATH):
    """Internal helper to open a read-only connection to the SQLite DB."""
    # URI enables opening in immutable / read-only mode which is enough for our tools
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# -----------------------------
#            TOOLS
# -----------------------------

def list_employee_categories() -> List[str]:
    """
    Return a list of all employee categories that are tracked individually.  
    The special aggregate row "total" is excluded from the result so that tools that act
    on a category can be used directly with any value returned here.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT category FROM employee_counts
            WHERE lower(category) <> 'total'
            ORDER BY category;
            """
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_total_employees_for_category(category: str) -> int:
    """
    Given an employee category (e.g. "passenger service personnel"), return the total number
    of active full-time equivalent employees that belong to that category across
    all operating divisions.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total FROM employee_counts
            WHERE lower(category) = lower(?)
            """,
            (category,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Category '{category}' not found in employee database.")
    return int(row[0])


def get_grand_total_employee_count() -> int:
    """
    Return the grand total of active full-time equivalent employees across all categories.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT total FROM employee_counts
            WHERE lower(category) = 'total'
            """
        )
        row = cur.fetchone()
    return int(row[0])


__all__ = [
    "list_employee_categories",
    "get_total_employees_for_category",
    "get_grand_total_employee_count",
]