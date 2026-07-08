"""tools.py

Abstraction layer (tool set) that an autonomous agent can employ to retrieve
and transform information required to answer the question:
    "disco losses improved by how much in 2001?"

The underlying data live in a local SQLite database that is created by
`synthetic_db_generator.py` (file name defaults to ``synthetic_finance.db``).

The tools exposed here purposefully avoid giving the final answer directly.
Instead they expose atomic capabilities that can be chained by an agent in
multiple hops:

1. Fetch the pretax loss figure (in millions) for any fiscal year that is
   present in the database.
2. Convert a value that is expressed in millions of dollars to its exact
   dollar amount (rounded to the nearest integer).

Using these two tools, an agent would typically:
    • call `get_pretax_loss_millions(2001)` → 58.0
    • call `get_pretax_loss_millions(2000)` → 31.0
    • compute the absolute difference in-code (or via an additional tool in
      an augmented environment)
    • call `million_to_dollar(27.0)` → 27000000

Keeping the tools minimal and generic makes the task non-trivial while still
fully solvable.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Union

# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_single_value(query: str, params: tuple) -> Union[float, int]:
    """Execute *query* with *params* against the synthetic DB and return the
    first column of the first row. Raise an error if no row is found.
    """
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' not found. Make sure the synthetic "
            "database has been generated before invoking the tools."
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for given parameters.")
        return row[0]


# ---------------------------------------------------------------------------
# Public tool functions
# ---------------------------------------------------------------------------

def get_pretax_loss_millions(year: int) -> float:
    """Return the pretax loss **in millions of dollars** for the specified
    *year* (e.g. ``2001``).

    Example
    -------
    >>> get_pretax_loss_millions(2001)
    58.0
    """
    query = (
        "SELECT pretax_loss_million "
        "FROM discontinued_operations_metrics "
        "WHERE year = ?;"
    )
    return float(_query_single_value(query, (year,)))


def million_to_dollar(amount_in_millions: float) -> int:
    """Convert *amount_in_millions* (e.g. ``27.0``) to its dollar value as an
    integer (e.g. ``27000000``).
    """
    return int(round(amount_in_millions * 1_000_000))


# Expose names that should be reachable by `vars(tools_module)` in agent code.
__all__ = [
    "get_pretax_loss_millions",
    "million_to_dollar",
]
