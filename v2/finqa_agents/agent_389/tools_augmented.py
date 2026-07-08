import sqlite3
from typing import List, Tuple

"""
Tools Augmented
===============
A richer set of helper functions that operate on the **augmented** synthetic
SQLite database produced by `synthetic_db_generator_augmented.py`.  The goal is
to provide a variety of abstractions—some essential, some merely distractors—so
that an agent must piece together multiple tool calls to reach the final
answer.

Key Design Choices
------------------
1. **Two-hop Retrieval Path**
   • The agent must first resolve the *category_id* that corresponds to the
     human-readable category name ("General and Administrative").
   • Only then can it fetch the yearly expense amounts.

2. **Noise / Trap Functions**
   • Functions such as `get_adjusted_expense` and category-specific shortcuts
     for Marketing, R&D, etc., are provided even though they are unnecessary
     for the target question.
   • These can lure a poorly-reasoned agent into irrelevant branches.

All expense values are expressed in **millions of USD**.
"""

DATABASE_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Core Utility Functions (likely needed)
# ---------------------------------------------------------------------------

def list_all_categories(db_path: str = DATABASE_PATH) -> List[str]:
    """Return the list of *names* of all expense categories in the database."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT name FROM categories ORDER BY category_id;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_category_id(category_name: str, db_path: str = DATABASE_PATH) -> int:
    """Given a category name (case-insensitive), return its internal ID.

    Raises
    ------
    ValueError
        If the category is not found.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT category_id FROM categories
         WHERE LOWER(name) = LOWER(?)
        """,
        (category_name,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"Unknown expense category: {category_name}")
    return int(row[0])


def get_expense_amount(category_id: int, year: int, db_path: str = DATABASE_PATH) -> float:
    """Fetch the raw expense amount (in millions) for *category_id* in *year*."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_million
          FROM expenses
         WHERE year = ? AND category_id = ?
        """,
        (year, category_id),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(
            f"No expense entry for category_id {category_id} in fiscal year {year}."
        )
    return float(row[0])


# ---------------------------------------------------------------------------
# Arithmetic Helper (re-exported from the simple tools file for convenience)
# ---------------------------------------------------------------------------

def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """Compute percentage change from *old_value* to *new_value*, rounded to 1 dp."""
    if old_value == 0:
        raise ValueError("old_value cannot be zero when calculating percentage change.")
    return round((new_value - old_value) / old_value * 100, 1)


# ---------------------------------------------------------------------------
# Distractor / Optional Convenience Functions
# ---------------------------------------------------------------------------

def get_marketing_expense(year: int, db_path: str = DATABASE_PATH) -> float:
    """Return Marketing expense for *year* (not needed for the target question)."""
    marketing_id = get_category_id("Marketing", db_path)
    return get_expense_amount(marketing_id, year, db_path)


def get_adjusted_expense(category_id: int, year: int, db_path: str = DATABASE_PATH) -> float:
    """Return the *adjusted* expense (expense + sum of adjustments).

    Note: For the "General and Administrative" category there are **no**
    adjustment rows, so the adjusted expense equals the raw expense.  The
    function is included as a potential red-herring.
    """
    base = get_expense_amount(category_id, year, db_path)

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT IFNULL(SUM(adj_amount), 0.0)
          FROM expense_adjustments ea
          JOIN expenses e ON e.expense_id = ea.expense_id
         WHERE e.category_id = ? AND e.year = ?
        """,
        (category_id, year),
    )
    adj = cur.fetchone()[0] or 0.0
    conn.close()

    return base + adj
