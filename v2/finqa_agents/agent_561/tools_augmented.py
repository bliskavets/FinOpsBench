"""
tools_augmented.py

An extended toolset that sits on top of the *augmented* synthetic_finance.db
produced by synthetic_db_generator_augmented.py.  The interface purposely
exposes the underlying data in several small, composable chunks so that an
agent has to perform multiple reasoning / tool-invocation hops to arrive at
the final answer.  A handful of distracting helper tools are also included to
increase the search space.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Dict, Any

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level helpers (internal – NOT intended to be called by the agent)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Any:
    """Run a query that is expected to return a single row / single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows. params=%s" % (params,))
    return row[0]

# ---------------------------------------------------------------------------
# Core (task-relevant) tools
# ---------------------------------------------------------------------------

def find_fiscal_year_id(ticker: str, year: int) -> int:
    """
    Look up the internal *fy_id* for a given company *ticker* and calendar *year*.

    Parameters
    ----------
    ticker : str
        Stock ticker symbol, e.g. "SNPS".
    year : int
        Fiscal year that ends 31-Oct-<year>.

    Returns
    -------
    int
        Internal fiscal-year identifier (primary key of the fiscal_years table).
    """
    return int(
        _fetch_one(
            "SELECT fy_id FROM fiscal_years f JOIN companies c ON c.company_id = f.company_id "
            "WHERE c.ticker = ? AND f.year = ?;",
            (ticker, year),
        )
    )


def get_component_amount(fy_id: int, component_name: str) -> int:
    """
    Retrieve the *amount_thousands* for a specified component of a fiscal year.

    Acceptable component names include (but are not limited to):
      • opening_balance
      • additions
      • other_adjustments
      • closing_balance

    Returns the amount in *thousands of USD*.
    """
    return int(
        _fetch_one(
            "SELECT amount_thousands FROM balance_components WHERE fy_id = ? AND component = ?;",
            (fy_id, component_name),
        )
    )


def compute_difference(minuend: int, subtrahend: int) -> int:
    """Return *minuend − subtrahend* as a convenience arithmetic tool."""
    return minuend - subtrahend

# ---------------------------------------------------------------------------
# Supplementary / potentially distracting tools
# ---------------------------------------------------------------------------

def list_company_tickers() -> List[str]:
    """Return a list of all ticker symbols present in the companies table."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT ticker FROM companies ORDER BY ticker ASC;")
    tickers = [r[0] for r in cur.fetchall()]
    conn.close()
    return tickers


def get_full_balance_breakdown(ticker: str, year: int) -> Dict[str, int]:
    """
    Return *all* balance component amounts for the specified ticker & year as a
dictionary.  This gives the agent everything at once but includes fields that
are irrelevant to the net-change task, adding potential distraction.
    """
    fy_id = find_fiscal_year_id(ticker, year)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT component, amount_thousands FROM balance_components WHERE fy_id = ?;",
        (fy_id,),
    )
    result = {row[0]: row[1] for row in cur.fetchall()}
    conn.close()
    return result


def random_nonfinancial_fact() -> str:
    """
    Return a static fun fact unrelated to finance.  Pure distraction designed to
    test whether the agent sticks to relevant tools.
    """
    return "Octopi have three hearts — two pump blood through the gills, and one pumps it through the body."