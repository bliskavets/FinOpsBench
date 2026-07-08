"""tools.py

A collection of high-level helper functions ("tools") that an agent can
use to retrieve financial metrics from the synthetic SQLite database and
combine them to answer questions.  No tool exposes raw SQL – each one is
an abstraction that performs a very specific task.

All tools are intentionally simple and stateless; they open the database,
run a read-only query and immediately close the connection.  This keeps
side-effects to a minimum and allows the agent to treat every call as
idempotent.
"""

from __future__ import annotations

import sqlite3
from typing import Optional


DB_PATH = "synthetic_finance.db"  # default location created by the DB generator


# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(year: int, metric: str) -> Optional[float]:
    """Internal helper – fetch a single numeric *value* for a given year / metric
    pair. Returns ``None`` if the row is not found.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            """
            SELECT value
            FROM financials
            WHERE year = ? AND metric = ?
            LIMIT 1;
            """,
            (year, metric),
        )
        row = cur.fetchone()
        return None if row is None else float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public agent-facing tools
# ---------------------------------------------------------------------------


def get_income_from_continuing_ops(year: int) -> float:
    """Return *income from continuing operations available to common
    stockholders* for the specified year (value is **in millions of USD**).

    Example
    -------
    >>> get_income_from_continuing_ops(2008)
    285.7
    """
    metric = (
        "income_from_continuing_operations_available_to_common_stockholders"
    )
    val = _fetch_single_value(year, metric)
    if val is None:
        raise ValueError(
            f"Income from continuing ops for year {year} was not found in DB"
        )
    return val


def get_basic_eps(year: int) -> float:
    """Return *basic earnings per share* (EPS) reported for the given year.

    Value is expressed in **USD per share** (e.g. 0.76).
    """
    metric = "basic_earnings_per_share"
    val = _fetch_single_value(year, metric)
    if val is None:
        raise ValueError(f"Basic EPS for year {year} was not found in DB")
    return val


def calculate_shares_outstanding(income_millions: float, basic_eps: float) -> float:
    """Calculate the **weighted-average number of common shares outstanding**
    (in millions) using the standard EPS formula:

    shares = income_from_continuing_operations_available_to_common_stockholders
             / basic_earnings_per_share

    The result is rounded to **one decimal place**, mirroring typical
    financial-statement presentation.
    """
    if basic_eps == 0:
        raise ZeroDivisionError("Basic EPS cannot be zero when calculating shares")
    shares = income_millions / basic_eps
    # Round to match statement precision (one decimal place)
    return round(shares, 1)


# A convenience wrapper that combines the above three hops for agents who
# prefer fewer calculations on their side.  This still relies on the two
# lower-level data-retrieval tools above, preserving a multi-hop path.

def get_basic_shares_outstanding(year: int) -> float:
    """Return the weighted-average basic shares outstanding (in millions) for
    the specified year.

    Internally, this helper fetches *income from continuing operations* and
    *basic EPS* separately and then performs the calculation via
    ``calculate_shares_outstanding``.
    """
    income = get_income_from_continuing_ops(year)
    eps = get_basic_eps(year)
    return calculate_shares_outstanding(income, eps)
