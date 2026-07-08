"""
Tools for querying synthetic finance database (non-augmented version)
Each tool is a thin abstraction over the SQLite database created by
`synthetic_db_generator.py`.  No tool gives direct access to SQL – only the
specific nuggets of information an agent may need.

The goal is to require the agent to perform at least two reasoning steps to
arrive at the final answer.  Therefore, the tools only expose *raw* yearly
figures (e.g. interest expense for a given year) – they do **not** compute the
percentage change themselves.
"""

from pathlib import Path
import sqlite3
from typing import Dict, List, Tuple

DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Low-level helper (NOT exposed to the agent)
###############################################################################

def _fetchone(query: str, params: Tuple):
    """Execute a SELECT that should return exactly one row / one column."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for parameters: %s" % (params,))
        return row[0]

###############################################################################
# Tools available to the agent
###############################################################################

def get_interest_expense(year: int) -> float:
    """Return the interest expense (in $ millions) for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2017)

    Returns
    -------
    float
        Interest expense for that year (unit: $ millions)
    """
    return float(
        _fetchone(
            "SELECT interest_expense FROM interest_financials WHERE year = ?", (year,)
        )
    )


def get_interest_incurred_and_capitalized(year: int) -> Tuple[float, float]:
    """Return a tuple (interest_incurred, capitalized_interest) for a year.

    Although not strictly necessary to compute the percentage change, exposing
    these two granular metrics encourages multi-hop reasoning and prevents a
    trivial single call that yields the final answer.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT interest_incurred, capitalized_interest
            FROM interest_financials WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year {year}")
        return float(row[0]), float(row[1])


def list_available_fiscal_years() -> List[int]:
    """Return a sorted list of fiscal years for which financial data exists."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM interest_financials ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]

__all__ = [
    "get_interest_expense",
    "get_interest_incurred_and_capitalized",
    "list_available_fiscal_years",
]