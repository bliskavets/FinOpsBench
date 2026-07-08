import sqlite3
from typing import List, Tuple, Dict, Union

"""
Augmented Toolset for the synthetic finance environment
------------------------------------------------------
These tools sit on top of the augmented SQLite database created by
`synthetic_db_generator_augmented.py`.  They purposefully expose small,
focused capabilities instead of raw SQL access so that an agent must call
several of them in sequence (multi-hop) to recover the information needed to
answer the task:

    "What was the average rent expense from 2011 to 2013 in millions?"

Some additional tools are included that are *not* required to answer the
question, thereby increasing the search space and potential for distraction.
"""

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _query_db(query: str, params: Union[Tuple, List] = ()):  # noqa: D401
    """Execute a read-only SQL query and return all rows (internal helper)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools that *may* be useful for the agent
# ---------------------------------------------------------------------------

def list_expense_categories() -> List[str]:
    """Return a list of all expense category names present in the database."""
    rows = _query_db("SELECT name FROM expense_category ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_years_with_expense_for_category(category_name: str) -> List[int]:
    """Return the fiscal years for which there is at least one expense record
    belonging to a given category.
    """
    rows = _query_db(
        """
        SELECT DISTINCT year
        FROM lease_expense
        WHERE category_id = (
            SELECT category_id FROM expense_category WHERE name = ?
        )
        ORDER BY year ASC;
        """,
        (category_name,),
    )
    return [r[0] for r in rows]


def get_expense_for_category_year(category_name: str, year: int) -> float:
    """Return the *total* amount (in millions) booked for a category in a given year.

    If multiple rows exist for the same (category, year) combination, their
    amounts are aggregated.
    """
    rows = _query_db(
        """
        SELECT SUM(amount_million)
        FROM lease_expense
        WHERE year = ?
          AND category_id = (
              SELECT category_id FROM expense_category WHERE name = ?
          );
        """,
        (year, category_name),
    )
    amount = rows[0][0]
    if amount is None:
        raise ValueError(
            f"No expense records found for category '{category_name}' in year {year}."
        )
    return float(amount)

# ---------------------------------------------------------------------------
# Supplementary / distractor tools (not needed for the current task)
# ---------------------------------------------------------------------------

def get_total_expense_for_year(year: int) -> float:
    """Return total expense (all categories combined) for a given fiscal year."""
    rows = _query_db(
        "SELECT SUM(amount_million) FROM lease_expense WHERE year = ?;", (year,)
    )
    return float(rows[0][0] or 0.0)


def get_top_expense_category_for_year(year: int) -> str:
    """Return the category with the highest spend for the provided year."""
    rows = _query_db(
        """
        SELECT ec.name, SUM(le.amount_million) AS total_amt
        FROM lease_expense le
        JOIN expense_category ec ON ec.category_id = le.category_id
        WHERE le.year = ?
        GROUP BY ec.name
        ORDER BY total_amt DESC
        LIMIT 1;
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No expenses recorded for fiscal year {year}.")
    return rows[0][0]

# Re-export public symbols
__all__ = [
    "list_expense_categories",
    "get_years_with_expense_for_category",
    "get_expense_for_category_year",
    "get_total_expense_for_year",
    "get_top_expense_category_for_year",
]