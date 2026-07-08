import sqlite3
from typing import List, Dict

"""
A richer collection of high-level tools that sit **on top** of the augmented
SQLite database produced by `synthetic_db_generator_augmented.py`.
The public API is intentionally fragmented so that an agent must chain several
calls in order to reach the final solution to the task about foreign currency
hedge losses.
"""

DB_PATH = "synthetic_finance.db"  # default location for the generated DB


# ---------------------------------------------------------------------------
#                          INTERNAL DB ACCESS LAYER
# ---------------------------------------------------------------------------

def _fetchall(query: str, params: tuple = ()) -> List[tuple]:
    """Run a read-only query and return all rows."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    finally:
        conn.close()
    return rows


def _fetchone(query: str, params: tuple = () ) -> tuple:
    """Run a read-only query and return a single row (or None)."""
    rows = _fetchall(query, params)
    return rows[0] if rows else None


# ---------------------------------------------------------------------------
#                             PUBLICLY EXPOSED TOOLS
# ---------------------------------------------------------------------------


def list_components_by_category(category: str) -> List[str]:
    """Return a list with the names of OCI components whose `category` matches
    the supplied value (case-insensitive).

    Example
    -------
    >>> list_components_by_category("currency")
    ['foreign currency translation', 'foreign currency hedges', 'cash flow hedges']
    """
    rows = _fetchall(
        "SELECT name FROM components WHERE LOWER(category) = LOWER(?) ORDER BY name;",
        (category,),
    )
    return [r[0] for r in rows]


def get_year_end_balance(component_name: str, fiscal_year: int) -> float:
    """Return the *pre-tax* accumulated OCI balance (in millions) for the given
    component at the specified fiscal year-end.
    
    Parameters
    ----------
    component_name : str
        Exact component name as stored in the DB.  The call is case-insensitive.
    fiscal_year : int
        Calendar year (e.g. 2007).
    """
    row = _fetchone(
        """
        SELECT ob.pre_tax
          FROM oci_balances ob
          JOIN components c   ON c.id  = ob.component_id
          JOIN fiscal_years y ON y.id  = ob.year_id
         WHERE LOWER(c.name) = LOWER(?) AND y.year = ?;
        """,
        (component_name, fiscal_year),
    )
    if row is None:
        raise ValueError(f"No balance found for component '{component_name}' in year {fiscal_year}.")
    return float(row[0])


def absolute_amount(value: float) -> float:
    """Utility tool that returns the absolute (positive) magnitude of *value*."""
    return abs(value)


def ratio(numerator: float, denominator: float) -> float:
    """Return *numerator / denominator*.  A separate call converts this into a
    human-readable percentage so that an agent must perform at least one extra
    step.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")
    return numerator / denominator


def ratio_to_percentage(r: float) -> float:
    """Convert a ratio (e.g. 0.1231) to a percentage value (e.g. 12.31)."""
    return r * 100.0


# ---------------------------------------------------------------------------
#                            DISTRACTOR / NOISE TOOLS
# ---------------------------------------------------------------------------


def random_finance_fact() -> str:
    """Return a harmless, random finance-related fact (not useful for the task).
    This exists solely to add breadth to the toolset and potentially mislead a
    poorly-guided agent.
    """
    import random

    FACTS = [
        "The first modern ETF was launched in 1993 and tracked the S&P 500 index.",
        "The Rule of 72 provides a shortcut for estimating how long an investment will take to double.",
        "In the U.S., equity markets are typically open 252 trading days per year.",
        "Negative interest rates were first implemented by Sweden's Riksbank in 2009.",
        "The term ‘unicorn’ refers to a privately-held startup valued at $1 billion or more.",
    ]
    return random.choice(FACTS)
