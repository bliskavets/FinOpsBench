import sqlite3
from typing import List, Tuple, Union

"""
Augmented tools layer that provides higher-level, *human-readable* abstractions on
 top of the sqlite database created by **synthetic_db_generator_augmented.py**.
The goal is to make the agent reason through several hops while also presenting
 a variety of potentially-distracting affordances.

All monetary amounts stored in the DB are expressed in *thousands* of dollars.
Unless stated otherwise, the functions below respect that convention.
"""

DB_PATH: str = "synthetic_finance.db"  # Expected default location of the db

# ---------------------------------------------------------------------------
# Helper – internal DB connection context manager
# ---------------------------------------------------------------------------

def _run_query(query: str, params: Tuple = ()) -> List[Tuple]:
    """Utility wrapper to run a read-only SQL query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows

# ---------------------------------------------------------------------------
# Core tools that are actually useful for the task
# ---------------------------------------------------------------------------

def get_year_end_balance(year: int) -> int:
    """Return the *raw* year-end money-pool balance for a given year (in thousands)."""
    rows = _run_query(
        """
        SELECT amount_thousands
        FROM money_pool_balances
        WHERE year = ?;""",
        (year,),
    )
    if not rows:
        raise ValueError(f"No balance found for year {year}.")
    return rows[0][0]


def is_year_receivable(year: int) -> bool:
    """Return True if the specified year-end balance is a *receivable* (>=0)."""
    rows = _run_query(
        """
        SELECT balance_type
        FROM money_pool_balances
        WHERE year = ?;""",
        (year,),
    )
    if not rows:
        raise ValueError(f"No balance flag found for year {year}.")
    return rows[0][0] == "receivable"


def list_years_in_range(start_year: int, end_year: int) -> List[int]:
    """Return a list of all years present in the DB in the inclusive [start, end] range."""
    rows = _run_query(
        """
        SELECT year FROM money_pool_balances
        WHERE year BETWEEN ? AND ?
        ORDER BY year;""",
        (start_year, end_year),
    )
    return [row[0] for row in rows]

# ---------------------------------------------------------------------------
# Unit-conversion tools (multi-hop enabler)
# ---------------------------------------------------------------------------

def get_conversion_factor(from_unit: str, to_unit: str) -> float:
    """
    Retrieve the multiplicative conversion factor to convert *from_unit* → *to_unit*.
    Example: ("thousand", "million") returns 0.001.
    """
    rows = _run_query(
        """
        SELECT factor
        FROM unit_conversions
        WHERE from_unit = ? AND to_unit = ?;""",
        (from_unit.lower(), to_unit.lower()),
    )
    if not rows:
        raise ValueError(f"No conversion factor found for {from_unit}->{to_unit}")
    return float(rows[0][0])


def convert_amount(amount: Union[int, float], from_unit: str, to_unit: str) -> float:
    """
    Convert *amount* expressed in *from_unit* to the target *to_unit* using the
    table-driven conversion factors.
    """
    factor = get_conversion_factor(from_unit, to_unit)
    return amount * factor

# ---------------------------------------------------------------------------
# Distractor / noise tools (NOT required to solve the task)
# ---------------------------------------------------------------------------

def get_total_transactions_amount(year: int) -> int:
    """Return the net sum of *all* money-pool transactions for the specified year."""
    rows = _run_query(
        """
        SELECT COALESCE(SUM(amount_thousands), 0)
        FROM money_pool_transactions
        WHERE year = ?;""",
        (year,),
    )
    return int(rows[0][0]) if rows else 0


def get_random_financial_statement_items(year: int, limit: int = 5) -> List[Tuple[str, float]]:
    """Return up to *limit* random items from the financial statements table (noise)."""
    rows = _run_query(
        """
        SELECT item_name, amount
        FROM financial_statement_items
        WHERE year = ?
        ORDER BY RANDOM()
        LIMIT ?;""",
        (year, limit),
    )
    return [(row[0], row[1]) for row in rows]

# ---------------------------------------------------------------------------
# __all__ declaration so that only the intended symbols are exposed on wildcard import
# ---------------------------------------------------------------------------

__all__ = [
    # Core tools
    "get_year_end_balance",
    "is_year_receivable",
    "list_years_in_range",
    "get_conversion_factor",
    "convert_amount",
    # Distractor tools
    "get_total_transactions_amount",
    "get_random_financial_statement_items",
]
