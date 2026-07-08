"""Set of high-level helper tools the agent can invoke to reason 
about valuation-allowance balances and their changes.  These tools are 
lightweight wrappers around the underlying SQLite database that was 
created by `synthetic_db_generator.py` in the previous step.

Every tool MUST stand on its own (no global state shared between calls) so
that an agent can call them in arbitrary order.  The database file is
looked for in the same directory as this tools.py module and is expected
be named `synthetic_finance.db`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Union

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_FILE = Path(__file__).with_name("synthetic_finance.db")


def _query_single_value(query: str, params: tuple) -> Union[int, float, str]:
    """Execute a query that returns a single scalar value and return it."""
    if not _DB_FILE.exists():
        raise RuntimeError(
            f"Database file '{_DB_FILE}' not found. Make sure to run the "
            "synthetic_db_generator.py script first."
        )
    with sqlite3.connect(_DB_FILE) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no result: %s with params %s" % (query, params))
        return row[0]

# ---------------------------------------------------------------------------
# EXPOSED TOOLS
# ---------------------------------------------------------------------------

def get_valuation_allowance_balance(year: int) -> int:
    """
    Return the valuation-allowance balance (signed integer, thousands of USD)
    for the given fiscal year.

    Args:
        year (int): four-digit fiscal year (e.g. 2013)

    Returns:
        int: the balance in *thousands* of USD (can be negative)
    """
    query = "SELECT balance_thousands FROM valuation_allowance_changes WHERE year = ?"
    balance = _query_single_value(query, (year,))
    return int(balance)


def craft_change_phrase(delta: int) -> str:
    """
    Convert a signed numeric difference into a human-readable phrase of the
    form "increased $ 24641 thousand" or "decreased $ 1234 thousand".

    Args:
        delta (int): signed difference (end – start) in thousands of USD.

    Returns:
        str: formatted phrase suitable as a final answer fragment.
    """
    direction = "increased" if delta > 0 else "decreased" if delta < 0 else "remained unchanged"
    return f"{direction} $ {abs(delta)} thousand"

# ---------------------------------------------------------------------------
# The list below will be introspected by the agent runner to obtain the set
# of available tools.  Only callables included in __all__ are exposed.
# ---------------------------------------------------------------------------

__all__ = [
    "get_valuation_allowance_balance",
    "craft_change_phrase",
]