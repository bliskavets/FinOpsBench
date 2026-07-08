import os
import sqlite3
from typing import List, Dict, Tuple

"""
A small toolkit that provides **abstracted** access to the synthetic finance
SQLite database.  No direct SQL access is exposed to the agent—only these
helper functions.  The tools are deliberately granular so that an agent must
combine at least two pieces of information (beginning‐of‐year and end‐of‐year
balances) to compute the requested net change.

Every monetary amount is expressed in thousands of dollars, mirroring the
footnote disclosure.
"""

# Database is created by `synthetic_db_generator.py` and lives in the same
# folder as this file (or the working directory when the agent runs).
DB_FILENAME = "synthetic_finance.db"

######################################################################
# Internal helper (not exposed as a tool)                             #
######################################################################

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Execute a query that must return exactly one row."""
    if not os.path.exists(DB_FILENAME):
        raise FileNotFoundError(
            f"Expected database '{DB_FILENAME}' not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No data returned for query: " + query)
    return row

######################################################################
# Public tool 1                                                       #
######################################################################

def get_year_end_unrecognized_tax_benefit_balance(fiscal_year: int) -> int:
    """Return the year–end balance of unrecognized tax benefits for *fiscal_year*.

    Example:  get_year_end_unrecognized_tax_benefit_balance(2007) → 20409
    """
    row = _fetch_one(
        "SELECT balance FROM tax_benefit_balances WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    return row[0]

######################################################################
# Public tool 2                                                       #
######################################################################

def get_all_unrecognized_tax_benefit_balances() -> List[Dict[str, int]]:
    """Return every stored year–end balance as a list of dictionaries.

    Each dictionary contains:
      • fiscal_year : int
      • balance     : int (thousands of dollars)
    The ordering is ascending by fiscal_year.
    """
    if not os.path.exists(DB_FILENAME):
        raise FileNotFoundError(
            f"Expected database '{DB_FILENAME}' not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(
            "SELECT fiscal_year, balance FROM tax_benefit_balances ORDER BY fiscal_year ASC;"
        )
        rows = cur.fetchall()
    return [{"fiscal_year": r[0], "balance": r[1]} for r in rows]

######################################################################
# Public tool 3                                                       #
######################################################################

def get_unrecognized_tax_benefit_movements_for_year(fiscal_year: int) -> List[Dict[str, int]]:
    """Return the list of individual movement items that affected the balance during *fiscal_year*.

    Each element of the returned list is a dictionary with keys:
      • description : str
      • amount      : int (signed, thousands of dollars)
    """
    if not os.path.exists(DB_FILENAME):
        raise FileNotFoundError(
            f"Expected database '{DB_FILENAME}' not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    with sqlite3.connect(DB_FILENAME) as conn:
        cur = conn.execute(
            "SELECT description, amount FROM tax_benefit_movements WHERE fiscal_year = ?;",
            (fiscal_year,),
        )
        rows = cur.fetchall()
    return [
        {"description": r[0], "amount": r[1]} for r in rows
    ]

__all__ = [
    "get_year_end_unrecognized_tax_benefit_balance",
    "get_all_unrecognized_tax_benefit_balances",
    "get_unrecognized_tax_benefit_movements_for_year",
]