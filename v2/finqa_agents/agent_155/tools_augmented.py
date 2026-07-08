import sqlite3
from typing import List, Optional, Tuple, Dict

"""
A richer – and slightly more confusing – toolkit for the augmented finance
SQLite database.  The tools purposely expose information at different levels
of granularity so that an LLM has to chain multiple calls (period ➜ period-id ➜
statistic ➜ maths) to solve the target question.

Public tools (the agent sees only the doc-strings – not the code):

1. find_period_id(period_text)
      Return the internal identifier used for the textual period label.
2. get_average_price_by_period_id(period_id)
      Fetch the average share-repurchase price that corresponds to the numeric
      period identifier.
3. get_average_price(period_text)
      Convenience wrapper that combines #1 and #2 in one hop.  Still provided
      so that agents can decide which abstraction layer they prefer.
4. calculate_percentage_change(start_value, end_value, *, decimals=1)
      Generic math helper for percentage growth / decline.

Noise / distraction helpers (do *not* help answer the target question but look
plausibly relevant):

• list_periods_for_year(year)
• get_remaining_buyback_budget(period_text)
• get_month_number(period_text)

The database file is assumed to be named `synthetic_finance.db` and to match
what `synthetic_db_generator_augmented.py` creates.
"""

_DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _query_one(query: str, params: Tuple) -> Optional[Tuple]:
    """Run *query* with *params* and return the first row (or None)."""
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchone()


def _query_all(query: str, params: Tuple = ()) -> List[Tuple]:
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()

# ---------------------------------------------------------------------------
# Public TOOLS that the agent can import & call
# ---------------------------------------------------------------------------

def find_period_id(period_text: str) -> Optional[int]:
    """Return the numeric *id* for a given period label.

    The lookup is case-insensitive.  If the period is unknown the function
    returns None.
    """
    row = _query_one(
        "SELECT id FROM periods WHERE lower(period_text) = lower(?) LIMIT 1;",
        (period_text,),
    )
    return None if row is None else int(row[0])


def get_average_price_by_period_id(period_id: int) -> Optional[float]:
    """Given a *period_id*, retrieve the average price paid per share.

    Returns None when the filing did not report an average price for that
    period.
    """
    row = _query_one(
        """
        SELECT average_price_paid
          FROM repurchase_stats
         WHERE period_id = ?
        """,
        (period_id,),
    )
    return None if row is None else row[0]


def get_average_price(period_text: str) -> Optional[float]:
    """Convenience helper that combines `find_period_id` and
    `get_average_price_by_period_id`.
    """
    pid = find_period_id(period_text)
    if pid is None:
        return None
    return get_average_price_by_period_id(pid)


def calculate_percentage_change(start_value: float, end_value: float, *, decimals: int = 1) -> float:
    """Compute percentage change from *start_value* to *end_value*.

    The mathematical formula applied is:  ((end - start) / start) × 100
    The result is rounded to *decimals* decimal places.
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero for percentage calculation")
    change = (end_value - start_value) / start_value * 100.0
    return round(change, decimals)

# ---------------------------------------------------------------------------
# Extra – potentially distracting – helpers
# ---------------------------------------------------------------------------

def list_periods_for_year(year: int) -> List[str]:
    """Return a list of textual period labels for *year* (chronological order)."""
    rows = _query_all(
        "SELECT period_text FROM periods WHERE year = ? ORDER BY month ASC;",
        (year,),
    )
    return [r[0] for r in rows]


def get_remaining_buyback_budget(period_text: str) -> Optional[float]:
    """Return the disclosed remaining authorisation for the share-buyback programme
    at the end of *period_text* (noise – irrelevant to the target question)."""
    pid = find_period_id(period_text)
    if pid is None:
        return None
    row = _query_one(
        "SELECT remaining_buyback_budget FROM budget_tracking WHERE period_id = ?;",
        (pid,),
    )
    return None if row is None else row[0]


def get_month_number(period_text: str) -> Optional[int]:
    """Utility to extract the calendar month (1-12) from a textual period label."""
    row = _query_one(
        "SELECT month FROM periods WHERE lower(period_text) = lower(?) LIMIT 1;",
        (period_text,),
    )
    return None if row is None else row[0]

# Explicit export list (what `from tools_augmented import *` would expose)
__all__ = [
    "find_period_id",
    "get_average_price_by_period_id",
    "get_average_price",
    "calculate_percentage_change",
    # noise helpers
    "list_periods_for_year",
    "get_remaining_buyback_budget",
    "get_month_number",
]