"""High-level helper functions ("tools") that an agent can call to
retrieve information from the synthetic finance database and perform
basic arithmetic/formatting.  All functions are intentionally small and
single-purpose so that answering the question requires *multiple* tool
invocations (multi-hop reasoning).

An agent framework such as `smolagents` can introspect the function
signatures and docstrings to decide which tool to call next.
"""
from __future__ import annotations

import os
import sqlite3
from typing import Optional

_DB_FILE = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


# ---------------------------------------------------------------------------
# 1. Low-level DB access helper (NOT exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_one(query: str, params: tuple) -> Optional[float]:
    """Run a SQL query that is expected to return a single row, single column.

    Parameters
    ----------
    query : str
        The SQL statement with placeholders (SQLite `?` style).
    params : tuple
        Parameters to bind to the placeholders.

    Returns
    -------
    Optional[float]
        The first column of the first row or ``None`` if no data found.
    """
    if not os.path.exists(_DB_FILE):
        raise FileNotFoundError(
            f"Database file '{_DB_FILE}' not found. Did you run the generator?"
        )

    with sqlite3.connect(_DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return None if row is None else row[0]


# ---------------------------------------------------------------------------
# 2. Tools exposed to the agent
# ---------------------------------------------------------------------------

def get_interest_rate(event_month_year: str) -> float:  # noqa: D401
    """Return the *effective* interest-payable rate (%) for a given event.

    The *event_month_year* must match the wording used in the filing
    excerpt, e.g. "august 2012", "december 2014".  If multiple rows exist
    for the same month-year (there is a deliberate decoy), the **first
    match inserted into the DB** is returned – mimicking a simplified
    human reading order.
    """
    rate = _fetch_one(
        """
        SELECT effective_rate_pct
          FROM interest_rate_modifications
         WHERE event_month_year = ?
         ORDER BY id ASC
         LIMIT 1;
        """,
        (event_month_year.lower(),),
    )

    if rate is None:
        raise ValueError(f"No interest-rate data found for '{event_month_year}'.")
    return float(rate)


def compute_difference(old_rate: float, new_rate: float) -> float:  # noqa: D401
    """Return *new_rate − old_rate* expressed in percentage points."""
    return new_rate - old_rate


def format_percentage(value: float) -> str:  # noqa: D401
    """Pretty-format a numeric difference with sign and two decimals.

    Examples
    --------
    >>> format_percentage(-0.2134)
    '-0.21%'
    >>> format_percentage(0.045)
    '+0.05%'
    """
    sign = "" if value < 0 else "+"
    return f"{sign}{value:.2f}%"


__all__ = [
    "get_interest_rate",
    "compute_difference",
    "format_percentage",
]