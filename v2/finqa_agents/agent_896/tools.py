"""Tool definitions for interacting with the synthetic finance database and
performing simple calculations needed to answer the question.

Every tool is a plain Python function with a clear human-readable docstring so
that an LLM agent can understand when and how to call it.  Each tool returns a
Python primitive (int or str).

NOTE:  All monetary values are stored in *millions of dollars* in the database.
"""

import sqlite3
from pathlib import Path
from typing import Union

# Path to the SQLite database that synthetic_db_generator.py creates.
DB_PATH = Path("synthetic_finance.db")

###########################################################################
#                         Low-level helper                                 #
###########################################################################

def _run_single_value_query(query: str, params: tuple) -> Union[int, float, None]:
    """Run a SQL query that is expected to return a single scalar value."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Make sure the synthetic "
            "database is generated before using the tools."
        )
    with sqlite3.connect(str(DB_PATH)) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None

###########################################################################
#                                 TOOLS                                   #
###########################################################################

def get_total_obligation_amount(category: str) -> int:
    """Return the total amount (in millions) of a given obligation category.

    Parameters
    ----------
    category : str
        The obligation category to look up, e.g. "other long-term liabilities".
 
    Returns
    -------
    int
        Total amount (in millions of dollars) for the specified category.
    """
    query = "SELECT total_amount_mil FROM obligations WHERE category = ?"
    result = _run_single_value_query(query, (category,))
    if result is None:
        raise ValueError(f"No obligation category called '{category}' found.")
    return int(result)


def get_expected_pension_contribution(year: int) -> int:
    """Return the expected contribution (in millions) to pension & post-retirement plans for a given year.

    The tool looks up the number that is embedded inside the broader
    'other long-term liabilities' category.
    """
    query = (
        "SELECT expected_contribution_mil "
        "FROM pension_contributions WHERE year = ?"
    )
    result = _run_single_value_query(query, (year,))
    if result is None:
        raise ValueError(f"No pension contribution recorded for year {year}.")
    return int(result)


def calculate_percentage(part: Union[int, float], whole: Union[int, float], precision: int = 1) -> str:
    """Calculate *part / whole* as a percentage and return a formatted string.

    Example
    -------
    >>> calculate_percentage(62, 1496)
    '4.1%'
    """
    if whole == 0:
        raise ZeroDivisionError("Cannot divide by zero when calculating percentage.")
    percentage = (part / whole) * 100.0
    fmt_string = f"{{:.{precision}f}}%"
    return fmt_string.format(percentage)
