import sqlite3
import math
from typing import Optional

"""
This module exposes high-level read-only helper functions ("tools") an agent can
invoke to reason about the company’s share-repurchase data stored in the local
SQLite database `synthetic_finance.db`.  These helper functions are the ONLY
way for an agent to fetch numeric information from the database – direct SQL
queries are **not** allowed.

The question we ultimately want to answer is:
    "What is the growth rate in the average price of shares from October to
     December 2009?"

To make the reasoning path multi-hop, a single tool does **not** give the final
answer outright.  Instead, the agent must:
    1. Retrieve the average price paid per share for the desired months using
       `get_average_price_paid`.  (two separate calls)
    2. Feed those two numbers into `calculate_percentage_growth` to compute the
       percentage change.

That two-step chain keeps the environment simple yet non-trivial and fully
verifiable.
"""

_DB_PATH = "synthetic_finance.db"


def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Utility: Execute the given query and return the first column of the first
    row, or None when no row is found or the value is NULL.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public TOOLS exposed to the agent
# ---------------------------------------------------------------------------

def get_average_price_paid(period: str) -> Optional[float]:
    """Return the *average price paid per share* for company share-repurchases
    during the specified period.

    Args:
        period: A period string exactly matching the `period` column stored in
                the database, e.g. "october 1-31 2009" (case-insensitive).

    Returns:
        The average price as a float (e.g. 24.54).  If the filing reported no
        price for that period the function returns None.
    """
    price = _fetch_one(
        """
        SELECT average_price_paid
          FROM share_repurchases
         WHERE lower(period) = lower(?)
        """,
        (period,),
    )
    return price


def calculate_percentage_growth(start_price: float, end_price: float, *, rounding: int = 1) -> float:
    """Calculate the percentage growth from `start_price` to `end_price`.

    The formula used is ((end - start) / start) * 100.

    Args:
        start_price: The initial price.
        end_price:   The final price.
        rounding:    Number of decimal places to round the result to (default 1).

    Returns:
        The growth rate expressed as a positive/negative float percentage,
        rounded to the requested precision.
    """
    if start_price == 0:
        raise ValueError("start_price cannot be zero when computing growth rate")

    growth = (end_price - start_price) / start_price * 100.0
    return round(growth, rounding)
