#!/usr/bin/env python3
"""
tools.py

A small collection of domain-oriented helper functions ("tools") that an agent
can call to retrieve information from the synthetic finance database and to
perform simple calculations.  These abstractions purposely hide direct SQL
access so that an agent needs to combine several tools in order to solve the
full task.

All amounts are expressed in millions, exactly as stored in the database.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite database and return all rows."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. "
            "Did you run synthetic_db_generator.py?"
        )

    with sqlite3.connect(_DB_PATH) as conn:
        conn.row_factory = sqlite3.Row  # access columns by name
        cur = conn.execute(query, params)
        return cur.fetchall()


# ---------------------------------------------------------------------------
# Public tools exposed to the agent
# ---------------------------------------------------------------------------

def list_available_metrics() -> List[str]:
    """Return a list of distinct metric categories available in the database."""
    rows = _query_db("SELECT DISTINCT category FROM trade_receivables ORDER BY category")
    return [row[0] for row in rows]


def get_trade_receivables_net_amount(year: int) -> float:
    """Return the *total trade receivables net* amount for the given year (in millions).

    Example usage:
        >>> get_trade_receivables_net_amount(2016)
        1639.0
    """
    rows = _query_db(
        """
        SELECT amount_millions
          FROM trade_receivables
         WHERE year = ? AND LOWER(category) = LOWER('total trade receivables net')
        """,
        (year,),
    )
    if not rows:
        raise ValueError(f"No entry for total trade receivables net in year {year}.")
    return float(rows[0][0])


def calculate_change(current: float, prior: float) -> float:
    """Return *current – prior* (in millions).  A positive number indicates an increase; negative indicates a decrease."""
    return current - prior


# Optional utility that an agent *might* find but is not required for the core task.

def get_metric_amount(year: int, category: str) -> float:
    """Generic helper to fetch the amount for an arbitrary metric and year.

    This function is broader than what is strictly needed for the question and
    may distract less-focused agents, increasing task difficulty slightly.
    """
    rows = _query_db(
        "SELECT amount_millions FROM trade_receivables WHERE year = ? AND LOWER(category) = LOWER(?)",
        (year, category),
    )
    if not rows:
        raise ValueError(f"No entry for category '{category}' in year {year}.")
    return float(rows[0][0])


__all__ = [
    "list_available_metrics",
    "get_trade_receivables_net_amount",
    "calculate_change",
    "get_metric_amount",
]