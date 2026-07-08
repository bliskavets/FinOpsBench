"""tools.py

Utility abstractions for accessing the synthetic finance database.
Each function is designed to expose a *single* useful piece of information
or computation while hiding the underlying SQL details from the agent.

All amounts are stored in millions of dollars.
"""

import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (kept private – not exposed as a tool) --------------------
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple = ()) -> Optional[float]:
    """Internal helper to run a SQL query that should return a single value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
# Public tool functions ------------------------------------------------------
# ---------------------------------------------------------------------------

def get_obligation_amount(category: str) -> Optional[float]:
    """
    Retrieve the *total* contractual obligation amount (in millions of dollars)
    for a given obligation category.

    Parameters
    ----------
    category : str
        The obligation category to query, e.g. "noncancelable_operating_leases".

    Returns
    -------
    float or None
        The numeric amount for the category, or None if the category does not
        exist.
    """
    query = """
        SELECT total
          FROM contractual_obligations
         WHERE category = ?
    """
    return _fetch_single_value(query, (category,))


def get_total_contractual_obligations() -> Optional[float]:
    """
    Return the *overall* total of all contractual obligations (in millions of
    dollars). This corresponds to the row labelled "total_contractual_obligations".
    """
    return get_obligation_amount("total_contractual_obligations")


def calculate_percentage(part: float, whole: float, round_to_int: bool = True) -> str:
    """
    Compute what percentage `part` is of `whole`.

    Parameters
    ----------
    part : float
        The numerator of the percentage calculation.
    whole : float
        The denominator of the percentage calculation.
    round_to_int : bool, default True
        If True, the resulting percentage is rounded to the nearest integer.

    Returns
    -------
    str
        Percentage formatted as a string with a trailing "%", e.g. "53%".
    """
    if whole == 0:
        raise ValueError("Cannot compute percentage: denominator is zero.")

    pct = (part / whole) * 100
    pct = round(pct) if round_to_int else pct
    return f"{int(pct)}%" if round_to_int else f"{pct}%"