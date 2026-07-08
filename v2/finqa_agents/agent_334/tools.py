"""tools.py – Abstractions on top of the synthetic finance database

These tools expose a *restricted* interface for querying the underlying
SQLite database that contains the 10 % sensitivity amounts.  The agent is
NOT allowed to run raw SQL; instead it must rely on these curated helper
functions and combine their outputs to reach the final answer.

For the current scenario the correct chain-of-thought should look roughly
as follows (the agent will have to figure this out by itself):

1. Call `fetch_sensitivity_amount('equity', 2013)`  ➜ 2256.0
2. Call `fetch_sensitivity_amount('total',  2013)`  ➜ 3778.0
3. Call `compute_percentage(2256.0, 3778.0)`        ➜ "60%"

To make the environment a bit richer we also expose `list_asset_categories`
which is *not* strictly necessary but could be useful for exploration – and
potentially a distraction.
"""
from __future__ import annotations

import os
import sqlite3
from functools import lru_cache
from typing import List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Helper: obtain a connection to the SQLite DB that was created by
#         synthetic_db_generator.py (default name: synthetic_finance.db)
# ---------------------------------------------------------------------------
_DB_PATH = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *new* connection in read-only mode (if supported)."""

    # SQLite URI for read-only mode.  If this fails (older Python), fall back
    # to a normal connection – the DB lives locally anyway.
    uri = f"file:{_DB_PATH}?mode=ro"
    try:
        return sqlite3.connect(uri, uri=True)
    except sqlite3.OperationalError:
        return sqlite3.connect(_DB_PATH)


# ---------------------------------------------------------------------------
# Core tools
# ---------------------------------------------------------------------------


def fetch_sensitivity_amount(category: str, year: int) -> float:
    """Return the 10 % sensitivity *amount* (in millions) for a given category
    and year.

    Example
    -------
    >>> fetch_sensitivity_amount("equity", 2013)
    2256.0
    """
    category_norm = category.strip().lower()
    query = (
        "SELECT amount FROM sensitivity_amounts "
        "WHERE lower(category) = ? AND year = ? LIMIT 1;"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (category_norm, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No data found for category '{category}' and year '{year}'."
        )
    (amount,) = row
    return float(amount)


def compute_percentage(part: Union[int, float], whole: Union[int, float]) -> str:
    """Compute *part / whole* expressed as a percentage and rounded to the
    nearest whole number.  Result is returned as a string with a trailing
    percent symbol – e.g. "60%".
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' cannot be zero when computing percentage.")

    pct = round((float(part) / float(whole)) * 100)
    return f"{pct}%"


@lru_cache(maxsize=8)
def list_asset_categories(year: Optional[int] = None) -> List[str]:
    """Return all distinct asset categories present in the database.

    If *year* is supplied, only categories that have data for that year are
    returned.  The categories are lower-cased for consistency.
    """
    if year is None:
        query = "SELECT DISTINCT lower(category) FROM sensitivity_amounts;"
        params: Tuple = ()
    else:
        query = (
            "SELECT DISTINCT lower(category) FROM sensitivity_amounts "
            "WHERE year = ?;"
        )
        params = (year,)

    with _get_connection() as conn:
        cur = conn.execute(query, params)
        cats = [row[0] for row in cur.fetchall()]
    return cats


# ---------------------------------------------------------------------------
# __all__ ensures that only the intended callables are exposed when doing
# `from tools import *`.
# ---------------------------------------------------------------------------
__all__ = [
    "fetch_sensitivity_amount",
    "compute_percentage",
    "list_asset_categories",
]