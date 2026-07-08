import sqlite3
from typing import List, Union

"""
Augmented tools built on top of the richer synthetic_finance.db produced by
`synthetic_db_generator_augmented.py`.

High-level design goals
-----------------------
1.  The key Research & Development (R&D) totals are *not* stored directly in the
    database.  Instead, they live in three child rows that roll-up into the
    parent category `research_and_development`.
2.  The tool set therefore exposes only primitives that operate on *individual*
    categories or help discover category hierarchy.  There is *no* single tool
    that returns the final aggregate or the growth rate in one hop – an agent
    has to compose several calls.
3.  Extra utilities and a handful of distraction helpers are provided to make
    the search space larger and more realistic.

Naming conventions
------------------
All category names are stored in snake_case and must be supplied in the same
form when calling the tools.
"""

DB_PATH = "synthetic_finance.db"  # default location

# ---------------------------------------------------------------------------
# Low-level data retrieval primitives
# ---------------------------------------------------------------------------

def _query_one(sql: str, params: tuple):
    """Internal helper to fetch a single row from SQLite."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    return row


def get_category_amount(category: str, year: int) -> Union[int, float]:
    """
    Retrieve the *direct* numeric amount booked under a specific `category` for
    the given fiscal `year`.

    Important: if the category is a *parent* with no direct booking (e.g.
    "research_and_development"), the function raises a ValueError.
    """
    row = _query_one(
        """
        SELECT fr.amount
        FROM financial_records fr
        JOIN expense_categories ec ON ec.id = fr.category_id
        WHERE ec.name = ? AND fr.fiscal_year = ?
        """,
        (category, year),
    )
    if row is None:
        raise ValueError(
            f"No direct booking for category '{category}' in year {year}."
        )
    return row[0]


# ---------------------------------------------------------------------------
# Category structure discovery tools
# ---------------------------------------------------------------------------

def list_child_categories(parent_category: str) -> List[str]:
    """
    Return the *direct* child categories belonging to `parent_category`.
    If the supplied category is a leaf (has no children) an empty list is
    returned.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT child.name
        FROM expense_categories parent
        JOIN expense_categories child ON child.parent_id = parent.id
        WHERE parent.name = ?
        ORDER BY child.name ASC
        """,
        (parent_category,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def has_children(category: str) -> bool:
    """Boolean helper that checks whether `category` has any children."""
    return len(list_child_categories(category)) > 0

# ---------------------------------------------------------------------------
# Analytical helpers (category-agnostic): math on raw numbers
# ---------------------------------------------------------------------------

def calculate_growth_rate(current_amount: Union[int, float], previous_amount: Union[int, float]) -> float:
    """
    Standard year-over-year growth rate.
    Returned value is a decimal fraction: −0.075  →  −7.5 %.
    """
    if previous_amount == 0:
        raise ZeroDivisionError("Previous amount is zero; growth undefined.")
    return (current_amount - previous_amount) / previous_amount


def format_percentage(value: float) -> str:
    """Friendly string: one decimal place, explicit sign for positive values."""
    sign = "" if value < 0 else "+"
    return f"{sign}{value * 100:.1f}%"

# ---------------------------------------------------------------------------
# Convenience utilities that *may* help but are not strictly necessary
# ---------------------------------------------------------------------------

def list_top_level_categories() -> List[str]:
    """Fetch all categories that have no parent (root of the hierarchy)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT name FROM expense_categories WHERE parent_id IS NULL ORDER BY name ASC;"
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def sum_category_children(parent_category: str, year: int) -> Union[int, float]:
    """
    Aggregate helper – returns the *sum* of amounts across all *direct* child
    categories for a given year.  This function purposefully does *not* walk
    deeper than one level to encourage iterative reasoning in agents.
    """
    children = list_child_categories(parent_category)
    if not children:
        raise ValueError(f"Category '{parent_category}' has no children to sum.")

    total = 0.0
    for child in children:
        total += get_category_amount(child, year)
    return total

# ---------------------------------------------------------------------------
# Distraction / informational helpers (non-critical for the target question)
# ---------------------------------------------------------------------------

def random_unrelated_fact() -> str:
    """Return an irrelevant but plausible sounding business fact."""
    import random

    facts = [
        "The company’s weighted-average tax rate on international earnings is 12.3%.",
        "Deferred revenue recognised in 2019 totalled $8.7 million.",
        "The supply-chain digitisation initiative reduced inventory days by 4.5 days year-over-year.",
    ]
    return random.choice(facts)
