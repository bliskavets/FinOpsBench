"""Augmented set of helper tools that operate on the **augmented**
SQLite database produced by `synthetic_db_generator_augmented.py`.

The goal is to expose *just enough* abstractions so that an agent can – via
several reasoning hops – derive the final answer to the prompt:
    "How much has the balance changed from 2013 to 2015?"

All monetary amounts are expressed in **thousands of USD** and returned as
signed integers unless stated otherwise.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# ---------------------------------------------------------------------------
# Internal helpers (NOT exposed as tools)
# ---------------------------------------------------------------------------

_DB_FILE = Path(__file__).with_name("synthetic_finance.db")


def _query_all(query: str, params: tuple = ()) -> List[tuple]:
    """Run *query* with *params* and return *all* resulting rows."""
    if not _DB_FILE.exists():
        raise RuntimeError(
            "Database file 'synthetic_finance.db' not found. Did you run "
            "synthetic_db_generator_augmented.py first?"
        )
    with sqlite3.connect(_DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()


def _query_scalar(query: str, params: tuple = ()) -> Union[int, float, str]:
    """Run *query* and return the first column of the first row."""
    rows = _query_all(query, params)
    if not rows:
        raise ValueError(f"No result for query: {query!r} {params!r}")
    return rows[0][0]

# ---------------------------------------------------------------------------
# PUBLIC TOOLS – these are the helpers that an agent can invoke
# ---------------------------------------------------------------------------

def get_beginning_valuation_allowance_balance(year: int) -> int:
    """Return the opening valuation-allowance balance for *year*.

    Args:
        year: Fiscal year (four-digit integer)

    Returns:
        Signed integer (thousands of USD) representing January 1 / beginning
        balance for the supplied fiscal year.
    """
    q = "SELECT balance_thousands FROM beginning_balances WHERE year = ?"
    return int(_query_scalar(q, (year,)))


def get_valuation_allowance_movements(year: int) -> List[Tuple[str, int]]:
    """Return *all* intra-year movements for the given fiscal year.

    Args:
        year: Fiscal year (four-digit integer)

    Returns:
        List of tuples ``(movement_type, amount_thousands)``.  The list may be
        empty if no movements were recorded for that year.
    """
    q = (
        "SELECT movement_type, amount_thousands "
        "FROM valuation_allowance_movements WHERE year = ?"
    )
    return [(str(t), int(a)) for t, a in _query_all(q, (year,))]


def get_total_valuation_allowance_movements(year: int) -> int:
    """Return the **sum** of all movement amounts for the given *year*.

    This is a convenience wrapper around ``get_valuation_allowance_movements``
    so that an agent can decide whether to aggregate itself or call this
    helper directly.
    """
    q = "SELECT COALESCE(SUM(amount_thousands), 0) FROM valuation_allowance_movements WHERE year = ?"
    return int(_query_scalar(q, (year,)))


def craft_change_phrase(delta: int) -> str:
    """Convert *delta* into the human-readable phrase required by the task."""
    direction = (
        "increased" if delta > 0 else "decreased" if delta < 0 else "remained unchanged"
    )
    return f"{direction} $ {abs(delta)} thousand"

# ---------------------------------------------------------------------------
# The list below will be introspected by the agent runner. Only callables that
# appear in *__all__* are made available to the language-model agent.
# ---------------------------------------------------------------------------

__all__ = [
    "get_beginning_valuation_allowance_balance",
    "get_valuation_allowance_movements",
    "get_total_valuation_allowance_movements",
    "craft_change_phrase",
]