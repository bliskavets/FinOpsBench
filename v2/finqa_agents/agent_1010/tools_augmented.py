import sqlite3
from typing import List, Tuple

"""
Augmented Tools Module
======================
This module exposes higher-level helper functions ("tools") that an agent can
invoke when interacting with the *augmented* synthetic database created by
`synthetic_db_generator_augmented.py`.

The design purposefully provides multiple abstraction layers so that solving
any finance-related question will usually require two or more tool calls.
For the current target question (percentage change in operating-lease rental
expense 2008→2009) the recommended path is:

1. call `get_category_id("operating_lease_rental")` ➜ obtain category_id == 1
2. call `get_yearly_expense(year, category_id)` twice (2008 and 2009)
3. call `calculate_percentage_change(old, new)` on the two amounts
4. post-process / round as required

Several other tools are exposed to mislead a careless agent (e.g. retrieving
random expenses, or working with other categories).
"""

_DB_PATH = "synthetic_finance.db"  # shared location for the sqlite file

###################################
# Low-level internal DB utilities #
###################################

def _query_rows(query: str, params: Tuple = ()) -> List[Tuple]:
    """Return all rows for the given SQL query (internal helper)."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()


def _query_single_value(query: str, params: Tuple = ()):  # noqa: D401
    """Query for a single scalar value and return it."""
    rows = _query_rows(query, params)
    if not rows:
        raise ValueError("Query returned no result for params %s" % (params,))
    return rows[0][0]

############################################
# Public tools that the LLM agent can call #
############################################

def list_expense_categories() -> List[str]:
    """
    Return the list of *names* of all available expense categories.
    Example: ["operating_lease_rental", "finance_lease_interest", ...]
    Helpful for exploration when the relevant category is unknown.
    """
    rows = _query_rows("SELECT category_name FROM expense_categories ORDER BY category_name ASC;")
    return [r[0] for r in rows]


def get_category_id(category_name: str) -> int:
    """
    Given a category name (case insensitive), return the numerical `category_id`.
    Raises ValueError if the category does not exist.
    """
    return int(
        _query_single_value(
            "SELECT category_id FROM expense_categories WHERE LOWER(category_name)=LOWER(?)", (category_name,)
        )
    )


def list_available_years() -> List[int]:
    """
    Return a sorted list of fiscal years present in the database.
    Useful to discover what time span is covered before querying specific
    amounts.
    """
    rows = _query_rows("SELECT year FROM years ORDER BY year ASC;")
    return [int(r[0]) for r in rows]


def get_yearly_expense(year: int, category_id: int) -> float:
    """
    Fetch the expense amount (in million USD) for the given `year` and
    `category_id` pair.
    The underlying table is `expense_records`.
    """
    return float(
        _query_single_value(
            """
            SELECT amount_million
            FROM expense_records
            WHERE year = ? AND category_id = ?
            """,
            (int(year), int(category_id)),
        )
    )


def get_operating_lease_expense(year: int) -> float:
    """
    Convenience wrapper that directly returns the *operating_lease_rental*
    expense for the supplied `year`.
    Internally resolves the category id and then delegates to
    `get_yearly_expense`.
    """
    cat_id = get_category_id("operating_lease_rental")
    return get_yearly_expense(year, cat_id)


def calculate_percentage_change(old_value: float, new_value: float) -> float:
    """
    Compute the percentage change from `old_value` → `new_value` with the
    standard formula: ((new - old) / old) * 100.
    The function purposefully does *not* round the result so that the calling
    agent can decide on formatting/rounding rules.
    """
    if old_value == 0:
        raise ValueError("Cannot compute percentage change when old_value is 0.")
    return (new_value - old_value) / old_value * 100.0

#########################################################
# Auxiliary / distraction tools (non-required for task) #
#########################################################

def get_random_expense(year: int) -> float:
    """Return a random expense amount from *any* category for the given year."""
    return float(
        _query_single_value(
            "SELECT amount_million FROM expense_records WHERE year = ? ORDER BY RANDOM() LIMIT 1;",
            (int(year),),
        )
    )


def sum_expenses_for_year(year: int) -> float:
    """
    Return the total of all expense categories for the specified fiscal year.
    Not directly useful for the current question but could be helpful for
    other tasks.
    """
    return float(
        _query_single_value(
            "SELECT SUM(amount_million) FROM expense_records WHERE year = ?;", (int(year),)
        )
    )
