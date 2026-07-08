"""tools.py – Abstractions over the synthetic finance database

These helper functions expose JUST ENOUGH information for an agent to
work out the answer to the question:
    "What was the average stock price in 2019? ($)"

The agent will have to:
    1. Retrieve how many shares (in millions) were repurchased in 2019.
    2. Retrieve the aggregate cost (in USD millions) of those repurchases.
    3. Divide (2) by (1) to obtain the average price per share.

Direct, raw SQL access is NOT provided – the agent must obtain the
intermediate values via the tools below and perform the arithmetic
itself.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict

_DB_PATH = Path("synthetic_finance.db").resolve()

# ---------------------------------------------------------------------------
# Low-level helper (internal use only – *not* exposed to the agent)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple[Any, ...]) -> Any:
    """Execute *query* expecting a single scalar result and return it."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned from database for params %s" % (params,))
    return row[0]

# ---------------------------------------------------------------------------
# Tools that the agent can invoke
# ---------------------------------------------------------------------------

def get_repurchase_shares_million(year: int) -> float:
    """Return the number of common shares our company repurchased in *year* (millions).

    Example usage (for 2019):
        >>> get_repurchase_shares_million(2019)
        2.1
    """
    query = """
        SELECT shares_million
          FROM repurchase_activity
         WHERE fiscal_year = ?
    """
    result = _fetch_single_value(query, (year,))
    return float(result)


def get_repurchase_cost_million(year: int) -> float:
    """Return the aggregate cash outlay (USD millions) for share repurchases in *year*.

    Example usage (for 2019):
        >>> get_repurchase_cost_million(2019)
        88.6
    """
    query = """
        SELECT cost_million
          FROM repurchase_activity
         WHERE fiscal_year = ?
    """
    result = _fetch_single_value(query, (year,))
    return float(result)

# Registry (optional – some agent frameworks look for this)
__all__: list[str] = [
    "get_repurchase_shares_million",
    "get_repurchase_cost_million",
]  
