"""Tools for querying the synthetic finance database and performing simple
calculations needed to answer questions about unrealized losses.

Each function is intentionally narrow in scope so that an agent has to chain
multiple calls to arrive at the final answer.
"""

import sqlite3
from pathlib import Path
from typing import Optional

# Default location of the database that is created by synthetic_db_generator.py
DB_PATH = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Helper – internal use only
# ---------------------------------------------------------------------------

def _query_single_value(query: str, params: tuple) -> Optional[float]:
    """Run a SQL query that is expected to return exactly one row with one column.

    Returns None if the row is not found. All numeric values in the DB are
    stored as REAL so they are returned as Python float objects.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite database at '{DB_PATH}'. Make sure the synthetic "
            "database generator has been executed before calling the tools."
        )

    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tool functions (ALL functions below are meant to be exposed to an LLM)
# ---------------------------------------------------------------------------

def get_after_tax_unrealized_loss(year: int) -> float:
    """Fetch the net (after-tax) unrealized loss for the given year, in millions.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2007).

    Returns
    -------
    float
        The after-tax unrealized loss in millions of dollars.
    """
    result = _query_single_value(
        """
        SELECT after_tax_loss_million
          FROM unrealized_losses
         WHERE year = ?
        """,
        (year,),
    )
    if result is None:
        raise ValueError(f"No after-tax unrealized loss found for year {year}.")
    return float(result)


def get_tax_provision_for_unrealized_loss(year: int) -> float:
    """Fetch the related tax provision (or benefit) for unrealized losses.

    The value represents the income-tax effect associated with the reported net
    unrealized loss for the specified year, expressed in millions of dollars.
    A positive number denotes a tax provision, while a negative number would
    denote a benefit.
    """
    result = _query_single_value(
        """
        SELECT tax_provision_million
          FROM unrealized_losses
         WHERE year = ?
        """,
        (year,),
    )
    if result is None:
        raise ValueError(f"No tax provision found for year {year}.")
    return float(result)


def combine_after_tax_and_tax_provision(after_tax_loss: float, tax_provision: float) -> float:
    """Convert an after-tax loss figure to the corresponding pre-tax amount.

    Pre-tax loss = after-tax loss  +  tax provision.

    Parameters
    ----------
    after_tax_loss : float
        Net unrealized loss after tax (in millions).
    tax_provision : float
        Related tax effect (in millions).

    Returns
    -------
    float
        Pre-tax unrealized loss in millions, rounded to one decimal place.
    """
    pre_tax = after_tax_loss + tax_provision
    # The narrative figures have a single decimal place; we preserve that.
    return round(pre_tax, 1)
