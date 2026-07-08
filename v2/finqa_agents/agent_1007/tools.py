"""tools.py

Human-readable, well-scoped helper functions ("tools") that an agent can
call to retrieve the atomic pieces of information required to solve the
question.  The agent is **not** given SQL access – each tool hides the SQL
and returns a concise Python object.

The minimal path to the answer requires *at least* two hops:
1. Fetch the headline 2010 balance (in millions) for the relevant category.
2. Convert that figure to billions (because the fair-value note is stated in
   billions) – we provide a dedicated converter tool so that the agent is
   forced to make an extra reasoning step.
3. Fetch the 2010 fair-value component (already in billions).
4. Perform arithmetic (outside the tools) to arrive at the final answer.

Only the tools – not a full solution – are implemented here.
"""

import sqlite3
from typing import Union

_DB_PATH = "synthetic_finance.db"  # expected default name created by the DB generator

# ---------------------------------------------------------------------------
# Low-level helper (internal) – **not** exported as a tool
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Union[int, float]:
    """Internal helper to fetch a single scalar value from the SQLite DB."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s params=%s" % (sql, params))
        return row[0]

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_financing_balance_millions(year: int, category: str) -> float:
    """
   Return the year-end balance *in millions of USD* for a given financing
   category (e.g. "securities purchased under resale agreements").  The value
   is obtained from the `financing_balances` table.
   """
    sql = (
        "SELECT amount_million FROM financing_balances "
        "WHERE year = ? AND category = ? LIMIT 1;"
    )
    return float(_query_single_value(sql, (year, category)))


def convert_millions_to_billions(amount_millions: float) -> float:
    """
   Convert an amount expressed in millions to billions (i.e. divide by 1,000).
   No rounding is performed – the raw float is returned.
   """
    return amount_millions / 1_000.0


def get_fair_value_component_billions(year: int, category: str) -> float:
    """
   Return the portion of the balance that is accounted for at fair value,
   expressed in *billions* of USD, for the specified year and category.  Data
   comes from the `fair_value_components` table.
   """
    sql = (
        "SELECT amount_billion FROM fair_value_components "
        "WHERE year = ? AND category = ? LIMIT 1;"
    )
    return float(_query_single_value(sql, (year, category)))

__all__ = [
    "get_financing_balance_millions",
    "convert_millions_to_billions",
    "get_fair_value_component_billions",
]