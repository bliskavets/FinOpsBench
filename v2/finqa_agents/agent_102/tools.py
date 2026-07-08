"""tools.py

A collection of high-level helper utilities ("tools") that an LLM agent can
invoke while working on the Citigroup contractual-obligations scenario.
The functions deliberately expose only task-specific, *human friendly* actions
instead of raw SQL so that the agent has to chain multiple tool calls to reach
its goal.

The database file is expected to have been generated beforehand by
`synthetic_db_generator.py` and to live at the default path
`synthetic_finance.db` (relative to the current working directory).  Each
function establishes its own short-lived SQLite connection; given the very
small data volume this is perfectly acceptable and keeps the code simple.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Optional

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helpers                                                             #
###############################################################################


def _fetch_one(query: str, params: Tuple) -> Optional[float]:
    """Execute *query* with *params* and return a single (first-column) value."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Database file not found. Be sure to run synthetic_db_generator.py first."
        )
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
    return row[0] if row is not None else None


###############################################################################
# Public agent-facing tools                                                    #
###############################################################################


def get_operating_lease_obligation(year: int) -> float:
    """Return Citigroup's operating-lease obligation (in millions USD) for *year*.

    Example usage (agent side):
        >>> amount_2009 = get_operating_lease_obligation(2009)
    """
    query = (
        "SELECT amount_million FROM contractual_obligations "
        "WHERE year = ? AND lower(category) = 'operating lease obligations'"
    )
    result = _fetch_one(query, (year,))
    if result is None:
        raise ValueError(f"No operating-lease data found for year {year}.")
    return float(result)


def compute_percentage_increase(old_amount: float, new_amount: float) -> float:
    """Compute percentage increase from *old_amount* to *new_amount*.

    The function returns the result as a floating-point number, **not** a formatted
    string, leaving formatting decisions to the caller.
    """
    if old_amount == 0:
        raise ZeroDivisionError("Old amount is zero – cannot compute percentage increase.")
    return (new_amount - old_amount) / old_amount * 100.0


# Expose public names for automatic tool discovery
__all__ = [
    "get_operating_lease_obligation",
    "compute_percentage_increase",
]