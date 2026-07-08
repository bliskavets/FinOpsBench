import sqlite3
from typing import List, Dict, Union

# ---------------------------------------------------------------------------
# tools.py
# ---------------------------------------------------------------------------
# This module exposes a *restricted* set of convenience functions ("tools")
# that an agent can invoke to indirectly retrieve information from the
# underlying SQLite database `synthetic_finance.db`.  Direct SQL access is
# deliberately disallowed – the agent must rely on these abstractions.
#
# Each public function is designed to be easily serialisable (only primitive
# arguments / return values) so that it can be wrapped by a tool-calling
# framework.  All functions are synchronous and side-effect free.
# ---------------------------------------------------------------------------

_DB_PATH = "synthetic_finance.db"  # default location; injected DB follows spec


# ————————————————————————————————————————————————————————————————
# Internal helpers
# ————————————————————————————————————————————————————————————————

def _fetch_one(query: str, params: tuple) -> Union[int, None]:
    """Run a SELECT that returns at most one row/column and fetch the value."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None


def _fetch_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run a SELECT that may return many rows and fetch all."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()


# ————————————————————————————————————————————————————————————————
# Public tool functions
# ————————————————————————————————————————————————————————————————

def list_available_financial_years() -> List[int]:
    """
    Return a sorted list of all fiscal years for which MST financial data is
    stored in the database.
    """
    rows = _fetch_all("SELECT year FROM mst_financials ORDER BY year ASC", ())
    return [r[0] for r in rows]


def get_net_sales_for_year(year: int) -> int:
    """
    Given a fiscal year, return MST's net sales (in millions) for that year.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2015).

    Returns
    -------
    int
        Net sales expressed in millions of USD. Raises ValueError if the year
        is not present in the database.
    """
    value = _fetch_one(
        "SELECT net_sales_millions FROM mst_financials WHERE year = ?", (year,)
    )
    if value is None:
        raise ValueError(f"No net-sales data found for year {year}.")
    return int(value)


def compute_average(values: List[int]) -> float:
    """
    Utility helper that returns the arithmetic mean of the provided numeric
    values.
    """
    if not values:
        raise ValueError("Cannot compute average of an empty list.")
    return sum(values) / len(values)
