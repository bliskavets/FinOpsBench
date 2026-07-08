"""
Augmented tools for the synthetic finance environment.
These helper functions expose *task-level* pieces of information while hiding
SQL details from the agent.  The design purposefully forces the agent to carry
out a multi-hop reasoning chain:

1. Retrieve the *signed* total net cash provided/used for financing for a
   particular fiscal year.
2. Obtain the list of individual cash-flow transaction amounts that belong to
   a specific financing category (e.g. share repurchases) for that year.
3. Add those amounts together (the helper `sum_amounts` is available) – the
   result is the absolute cash outflow allocated to that category.
4. Convert the overall net-cash figure to an absolute magnitude (helper
   `absolute_value`).
5. Compute the percentage outside of the tools.

Several extra utilities are included to increase the search space for the
agent.  They are *not* required to arrive at the solution but can easily be
confused as relevant.

All monetary figures are expressed in **millions of U.S. dollars**.
"""

import sqlite3
from typing import List, Any, Union

DATABASE_FILE = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal low-level helpers (not exported)
# ---------------------------------------------------------------------------


def _fetch_one(query: str, params: tuple) -> Any:
    """Run a query and return a single scalar result."""
    with sqlite3.connect(DATABASE_FILE) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for the provided parameters.")
        return row[0]


def _fetch_all(query: str, params: tuple) -> List[tuple]:
    """Run a query and return *all* matching rows."""
    with sqlite3.connect(DATABASE_FILE) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        if not rows:
            raise ValueError("No rows found for the provided parameters.")
        return rows


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def get_total_net_cash_financing(year: int) -> float:
    """Return the signed net cash provided (positive) or used (negative)
    for financing activities in the given fiscal year."""
    query = "SELECT total_net_cash_financing FROM fiscal_years WHERE year = ?;"
    return _fetch_one(query, (year,))



def list_category_names() -> List[str]:
    """Return **all** financing category names known in the database.
    Example output: ["cash_dividends", "share_repurchases", ...]
    """
    query = "SELECT category_name FROM financing_categories ORDER BY category_name;"
    rows = _fetch_all(query, tuple())
    return [r[0] for r in rows]



def get_transactions_for_category(year: int, category_name: str) -> List[float]:
    """Return a list of *signed* transaction amounts that belong to the specified
    category for the requested fiscal year.  Negative numbers indicate a cash
    outflow (e.g., share buy-back), positive indicate in-flow (e.g., share
    issuance).
    """
    query = (
        "SELECT ft.amount "
        "FROM financing_transactions AS ft "
        "JOIN financing_categories AS fc ON ft.category_id = fc.category_id "
        "WHERE ft.year = ? AND fc.category_name = ?;"
    )
    rows = _fetch_all(query, (year, category_name))
    return [r[0] for r in rows]



def sum_amounts(numbers: List[Union[int, float]]) -> float:
    """Return the arithmetic sum of a list of numeric values."""
    return float(sum(numbers))



def absolute_value(number: float) -> float:
    """Return the non-negative magnitude of the provided number."""
    return abs(number)


# ---------------------------------------------------------------------------
# Distractor / non-essential helpers (may mislead a careless agent)
# ---------------------------------------------------------------------------


def get_fiscal_year_commentary(year: int) -> str:
    """Return the plain-text commentary stored for a fiscal year.  *Irrelevant* to
    the numerical calculation but might look useful at first glance."""
    query = "SELECT commentary FROM fiscal_years WHERE year = ?;"
    return _fetch_one(query, (year,))


__all__ = [
    "get_total_net_cash_financing",
    "list_category_names",
    "get_transactions_for_category",
    "sum_amounts",
    "absolute_value",
    "get_fiscal_year_commentary",  # intentionally exported although unneeded
]
