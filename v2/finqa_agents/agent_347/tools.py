"""tools.py
A minimal set of high-level helper functions ("tools") that an agent can
call to retrieve information from the synthetic finance database created by
`synthetic_db_generator.py`.

Each tool has a human–readable name and a short docstring that will be shown
verbatim to the language-model agent.  Direct SQL access is *not* exposed;
all interaction must go through the abstractions below.

All helper functions open the database in read-only mode and close the
connection automatically, so they are safe for concurrent calls.
"""

from __future__ import annotations

import os
import sqlite3
from typing import List, Tuple

# ---------------------------------------------------------------------------
# Internal helpers (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_FILENAME = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_db(query: str, params: Tuple = ()) -> List[Tuple]:
    """Run a read-only query against the SQLite DB and return all rows."""
    uri = f"file:{_DB_FILENAME}?mode=ro"
    with sqlite3.connect(uri, uri=True) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        rows = cur.fetchall()
    return rows

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def get_number_of_doors(location: str) -> int:
    """Return the number of doors for the given geographic *location*.

    The *location* must exactly match one of the entries stored in the
    database, e.g. "united states and canada", "europe", or "total".
    If the location is not found, an exception will be raised.
    """
    rows = _query_db(
        "SELECT number_of_doors FROM distribution_channels WHERE LOWER(location)=LOWER(?)",
        (location,),
    )
    if not rows:
        raise ValueError(f"Location '{location}' not found in database")
    return rows[0][0]


def list_all_locations() -> List[str]:
    """Return a list of all geographic locations that have door counts."""
    rows = _query_db("SELECT location FROM distribution_channels ORDER BY id")
    return [r[0] for r in rows]


def compute_percentage(part: int, whole: int, decimals: int = 0) -> str:
    """Utility function that converts *part* / *whole* into a percentage.

    By default the result is rounded to an integer and returned as a string
    with a trailing percent sign – e.g. "60%".  The *decimals* argument can
    be used to request a fixed number of decimal places.
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' value cannot be zero when computing percentage.")
    pct = part / whole * 100
    if decimals == 0:
        return f"{round(pct)}%"
    return f"{pct:.{decimals}f}%"