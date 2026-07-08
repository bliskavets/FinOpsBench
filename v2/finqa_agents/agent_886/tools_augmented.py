import os
import sqlite3
from typing import List, Tuple, Dict, Any

"""
A richer toolbox that exposes *abstract* finance-related capabilities to an
agent.  These helpers sit on top of the augmented synthetic_finance.db produced
by `synthetic_db_generator_augmented.py`.

IMPORTANT:  The agent is expected to perform several hops to arrive at the
answer.  No tool provides the final answer outright; instead, the agent must
combine multiple calls.
"""

###############################################################################
# Constants & internal helpers (NOT visible to the agent)
###############################################################################

DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_conn():
    """Internal helper that returns a context-managed SQLite connection."""
    return sqlite3.connect(DB_PATH)


def _fetchone(query: str, params: Tuple[Any, ...] = ()):
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _fetchall(query: str, params: Tuple[Any, ...] = ()):
    with _get_conn() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools – these functions constitute the agent’s action space.
###############################################################################

def list_expense_categories() -> List[str]:
    """Return the list of distinct expense category names available in the dataset."""
    rows = _fetchall("SELECT name FROM categories ORDER BY name ASC;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """Return the internal identifier associated with a given expense category name.

    Raises
    ------
    ValueError
        If the specified category does not exist.
    """
    row = _fetchone("SELECT id FROM categories WHERE name = ?;", (category_name,))
    if row is None:
        raise ValueError(f"Unknown category: {category_name}")
    return row[0]


def list_years_with_quarterly_data() -> List[int]:
    """Return a sorted list of years for which *any* quarterly expense data exists."""
    rows = _fetchall("SELECT DISTINCT year FROM quarterly_expenses ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_quarterly_expenses(year: int, category_name: str) -> List[Tuple[int, int]]:
    """Return a list of (quarter, amount_million) tuples for a given year & category.

    The result is sorted by quarter ascending.  If no data exists, an empty list
    is returned.
    """
    cat_id = get_category_id(category_name)
    rows = _fetchall(
        """
        SELECT quarter, amount_million
        FROM quarterly_expenses
        WHERE year = ? AND category_id = ?
        ORDER BY quarter ASC;
        """,
        (year, cat_id),
    )
    return [(q, amt) for q, amt in rows]


def get_annual_expense(year: int, category_name: str) -> int:
    """Calculate the annual (sum of four quarters) expense in millions.

    This is a *convenience* abstraction; it still requires the agent to specify
    both the year and the relevant category.
    """
    quarterly = get_quarterly_expenses(year, category_name)
    if not quarterly:
        raise ValueError(
            f"No quarterly data found for year {year} and category {category_name}"
        )
    return sum(amount for _q, amount in quarterly)


def compute_simple_average(numbers: List[int]) -> int:
    """Return the integer average (rounded down) of a list of numbers."""
    if not numbers:
        raise ValueError("Empty list provided to compute_simple_average()")
    return sum(numbers) // len(numbers)

###############################################################################
# Distraction / supplementary tools (not needed for the shortest correct plan)
###############################################################################

def get_total_expenses_for_year(year: int) -> int:
    """Return the sum of *all categories* for the supplied year (in millions)."""
    row = _fetchone(
        "SELECT SUM(amount_million) FROM quarterly_expenses WHERE year = ?;",
        (year,),
    )
    return row[0] if row and row[0] is not None else 0


def get_random_financial_fact() -> str:
    """Return a random fun (and irrelevant) financial fact.

    Intended as decoy information – the content is unrelated to the question.
    """
    import random

    facts = [
        "A unicorn startup is valued at over $1 billion.",
        "The Rule of 72 estimates doubling time for an investment.",
        "The first stock exchange was established in Amsterdam in 1602.",
        "High-frequency trading can execute thousands of orders per second.",
    ]
    return random.choice(facts)
