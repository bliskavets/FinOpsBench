import os
import sqlite3
from typing import List, Tuple, Dict

"""
-------------------------------------------------------------------------------
Augmented Toolset – tools_augmented.py
-------------------------------------------------------------------------------
These tools sit on top of the *augmented* version of the synthetic finance
SQLite database produced by `synthetic_db_generator_augmented.py`.

Their purpose is to expose **small, task-oriented helper functions** that an
LLM-style agent can chain together to ultimately answer questions about SG&A
rent expense.  No direct SQL access is exposed; every query is wrapped in a
narrow, human-readable function ("tool").

Important design notes
----------------------
1.  Multi-hop reasoning is encouraged.  For example, an agent must typically
    • discover which category IDs correspond to rent expense, then
    • fetch yearly amounts category-by-category, finally
    • compute the arithmetic across years.

2.  A smattering of *decoy* helpers are included – these return real data but
    are not required to solve the exact benchmark question.  They exist only
    to increase the search space for the agent.
-------------------------------------------------------------------------------
"""

_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exported as tools)                                    #
###############################################################################

def _execute_sql(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a parameterised, read-only SQL query against the finance DB."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
        return rows
    finally:
        conn.close()

###############################################################################
# Public tool: schema discovery                                               #
###############################################################################

def list_all_expense_categories() -> List[str]:
    """Return *all* SG&A category names available in the system."""
    rows = _execute_sql("SELECT category_name FROM expense_categories ORDER BY category_name;")
    return [r[0] for r in rows]

###############################################################################
# Public tool: search helpers                                                 #
###############################################################################

def find_category_ids_by_keyword(keyword: str) -> List[int]:
    """
    Search category names for a case-insensitive keyword.

    Parameters
    ----------
    keyword : str
        Keyword fragment to look for (e.g., "rent expense").

    Returns
    -------
    list[int]
        Category IDs whose names contain the keyword.
    """
    keyword_like = f"%{keyword.lower()}%"
    rows = _execute_sql(
        """
        SELECT id FROM expense_categories
         WHERE LOWER(category_name) LIKE ?
        ORDER BY id;
        """,
        (keyword_like,),
    )
    return [int(r[0]) for r in rows]

###############################################################################
# Public tool: numeric retrieval                                              #
###############################################################################

def get_expense_amount(year: int, category_id: int) -> float:
    """
    Retrieve the SG&A expense (in millions of USD) for a given year / category.

    Raises ValueError if the combination is not found.
    """
    rows = _execute_sql(
        "SELECT amount_million FROM sga_expense WHERE year = ? AND category_id = ?;",
        (year, category_id),
    )
    if not rows:
        raise ValueError(f"No SG&A data for year={year}, category_id={category_id}.")
    return float(rows[0][0])

###############################################################################
# Public tool: aggregation helpers                                            #
###############################################################################

def sum_amounts(amounts: List[float]) -> float:
    """
    Utility to add up a list of monetary amounts (expressed in millions).
    Provided to discourage agents from performing arithmetic *inline* and
    instead funnel that reasoning through explicit tool calls.
    """
    return float(sum(amounts))

###############################################################################
# Public tool: analytics helpers                                              #
###############################################################################

def calculate_percentage_change(previous_amount: float, new_amount: float) -> float:
    """
    Calculate the percentage change from *previous_amount* → *new_amount*.
    Returned value is *not* rounded – caller can decide on presentation.
    """
    if previous_amount == 0:
        raise ZeroDivisionError("Cannot compute percentage change from zero baseline.")
    return (new_amount - previous_amount) / previous_amount * 100.0

###############################################################################
# Decoy / distraction tools (agents don’t need these for the benchmark)       #
###############################################################################

def get_random_other_category_ids(sample_size: int = 2) -> List[int]:
    """Return a random selection of non-rent SG&A category IDs (noise)."""
    rows = _execute_sql(
        "SELECT id FROM expense_categories WHERE category_name NOT LIKE 'Rent Expense%' ORDER BY RANDOM() LIMIT ?;",
        (sample_size,),
    )
    return [int(r[0]) for r in rows]

# Exportable symbol list – avoids accidental leakage of internal helpers.
__all__ = [
    "list_all_expense_categories",
    "find_category_ids_by_keyword",
    "get_expense_amount",
    "sum_amounts",
    "calculate_percentage_change",
    "get_random_other_category_ids",
]