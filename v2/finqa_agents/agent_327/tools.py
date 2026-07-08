"""tools.py
---------
A small collection of **tools** (callable Python functions) that an LLM agent
can use to retrieve information from the synthetic finance database and to
perform very basic numerical calculations.  Only the abstractions that are
necessary to answer the question

    "In 2008 what was the percentage change in the unrecognized tax benefits?"

are exposed.  The agent is *not* given raw SQL access – instead it must work
through these purpose-built helper functions.
"""

import sqlite3
from typing import List, Tuple

_DB_PATH = "synthetic_finance.db"  # All tools assume the DB lives at this path.

# ---------------------------------------------------------------------------
# Helper (internal) utilities
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the SQLite database."""
    # The URI with query parameter `mode=ro` opens the DB read-only.  This makes
    # the tools side-effect free.
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Public tool functions – these are what the agent can call
# ---------------------------------------------------------------------------

def list_unrecognized_tax_benefit_points(fiscal_year: int) -> List[str]:
    """Return all point-in-year labels that exist for the given fiscal year.

    Example output: ["beginning", "ending"]
    """
    query = (
        "SELECT DISTINCT point_in_year FROM unrecognized_tax_benefits "
        "WHERE fiscal_year = ? ORDER BY point_in_year"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (fiscal_year,))
        rows = [r[0] for r in cur.fetchall()]
    return rows


def get_unrecognized_tax_benefit_amount(fiscal_year: int, point_in_year: str) -> int:
    """Return the amount (in thousands) for the specified fiscal year and point.

    Parameters
    ----------
    fiscal_year : int
        The fiscal year of interest, e.g. 2008
    point_in_year : str
        A label such as "beginning" or "ending"

    Returns
    -------
    int
        The amount expressed in thousands of dollars.
    """
    query = (
        "SELECT amount_thousands FROM unrecognized_tax_benefits "
        "WHERE fiscal_year = ? AND point_in_year = ? LIMIT 1"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (fiscal_year, point_in_year))
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No record found for fiscal_year={fiscal_year}, point_in_year='{point_in_year}'"
            )
    return row[0]


def calculate_percentage_change(start_amount: int, end_amount: int, decimals: int = 1) -> float:
    """Compute the percentage change from `start_amount` to `end_amount`.

    The result is rounded to `decimals` decimal places.
    """
    if start_amount == 0:
        raise ZeroDivisionError("start_amount cannot be zero when computing a percentage change")
    pct = (end_amount - start_amount) / start_amount * 100
    return round(pct, decimals)

# ---------------------------------------------------------------------------
# Friendly __all__ so that `from tools import *` only exports the public API
# ---------------------------------------------------------------------------

__all__ = [
    "list_unrecognized_tax_benefit_points",
    "get_unrecognized_tax_benefit_amount",
    "calculate_percentage_change",
]