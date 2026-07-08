import os
import sqlite3
from typing import Optional

# Default path to the synthetic database.  An agent/user can override this by
# setting the environment variable `SYNTHETIC_FINANCE_DB` if desired.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a query that returns a single numeric cell."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


def get_net_income_increase_millions(year: int) -> Optional[float]:
    """
    Retrieve the *increase* in net income (expressed in millions of dollars)
    that the company recorded for the specified fiscal `year` compared with the
    preceding year.

    Parameters
    ----------
    year : int
        The fiscal year for which the net-income increase figure is requested.

    Returns
    -------
    float | None
        The net-income increase, in millions, if the data exists; otherwise
        ``None``.
    """
    query = "SELECT increase_mm FROM net_income_changes WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def get_income_tax_benefit_millions(year: int) -> Optional[float]:
    """
    Retrieve the amount (in millions of dollars) of income-tax benefit that was
    recognised in the given fiscal `year`.

    Parameters
    ----------
    year : int
        The fiscal year for which the income-tax benefit figure is requested.

    Returns
    -------
    float | None
        The income-tax benefit, in millions, if the data exists; otherwise
        ``None``.
    """
    query = "SELECT benefit_mm FROM income_tax_benefits WHERE year = ?;"
    return _fetch_single_value(query, (year,))


__all__ = [
    "get_net_income_increase_millions",
    "get_income_tax_benefit_millions",
]