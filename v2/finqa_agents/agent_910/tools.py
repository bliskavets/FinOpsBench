"""tools.py
A minimal yet compositional toolset that allows an agent to retrieve specific
quarter-level metrics from the synthetic SQLite database and to compare two
numeric values.  The idea is that the agent must chain several tool calls to
obtain the final yes/no answer:

1. Call `get_quarter_high_price` for Q1-2011 and Q4-2011.
2. Use `is_first_value_higher` to determine whether the first value is greater
   than the second.
3. Repeat the above two steps for the dividend figures via
   `get_quarter_dividend`.
4. Combine the two Boolean results to decide on the overall answer.

The agent therefore has to perform at least two hops (and realistically four
if it re-uses the comparison helper for both metrics).
"""

import sqlite3
from typing import Optional

# By default all tools look for the database under this file name.  Callers can
# override the path by passing the optional `db_path` argument.
DB_DEFAULT_PATH = "synthetic_finance.db"


# ---------------------------------------------------------------------------
# Internal helper – not exposed as a tool but shared by the public wrappers.
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple, db_path: str) -> Optional[float]:
    """Execute *query* with *params* and return the first column of the first row.

    A tiny abstraction that opens a read-only connection, fetches the scalar
    result and then closes the connection again to keep the public helpers
    lean.
    """
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools – these are what the agent can call.
# ---------------------------------------------------------------------------

def get_quarter_high_price(year: int, quarter: str, db_path: str = DB_DEFAULT_PATH) -> Optional[float]:
    """Return the *high* share-price for the given fiscal *year* and *quarter*.

    Example usage:
        >>> get_quarter_high_price(2011, "1st")
        93.53
    """
    return _fetch_single_value(
        "SELECT high_price FROM quarters WHERE fiscal_year = ? AND quarter = ?;",
        (year, quarter),
        db_path,
    )


def get_quarter_dividend(year: int, quarter: str, db_path: str = DB_DEFAULT_PATH) -> Optional[float]:
    """Return the dividend-per-share for the specified *year* and *quarter*."""
    return _fetch_single_value(
        "SELECT dividend FROM quarters WHERE fiscal_year = ? AND quarter = ?;",
        (year, quarter),
        db_path,
    )


def is_first_value_higher(val_a: float, val_b: float) -> bool:
    """Generic numeric comparison.

    Returns True if *val_a* is strictly greater than *val_b*; otherwise False.
    The helper intentionally performs *no* database work – it exists so that an
    agent must call a *second* tool to interpret the two scalar values it has
    fetched, encouraging multi-hop reasoning.
    """
    if val_a is None or val_b is None:
        raise ValueError("Cannot compare None values – one of the inputs was NULL")
    return val_a > val_b
