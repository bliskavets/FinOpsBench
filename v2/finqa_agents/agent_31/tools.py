"""tools.py
A small collection of domain-specific helper functions ("tools") that give
controlled, read-only access to the synthetic_finance.db database.  These
functions are the only approved way for an agent to retrieve information about
quarterly revenue percentages.

Each tool is intentionally narrow in scope so that an agent has to compose
multiple calls (multi-hop reasoning) to arrive at the final answer.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

# Default database name – this is the same name used by the generator script.
_DB_PATH = Path("synthetic_finance.db")


# ---------------------------------------------------------------------------
# Internal helpers (not exposed as tools)
# ---------------------------------------------------------------------------

def _get_conn() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* connection to the SQLite database."""

    if not _DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected database file '{_DB_PATH}' was not found. Make sure to run "
            "synthetic_db_generator.py before using the tools."
        )

    # Open in read-only mode to guarantee we do not mutate the DB from a tool.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


# ---------------------------------------------------------------------------
# PUBLIC TOOLS
# ---------------------------------------------------------------------------

def list_available_quarters(year: int) -> List[str]:
    """Return a list of quarter names (e.g. "first", "second", …) that have
    revenue data for the given *year*.

    Example usage:
    >>> list_available_quarters(2016)
    ['first', 'second', 'third', 'fourth']
    """

    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT quarter FROM revenue_quarterly
            WHERE year = ?
            ORDER BY CASE quarter
                WHEN 'first'  THEN 1
                WHEN 'second' THEN 2
                WHEN 'third'  THEN 3
                WHEN 'fourth' THEN 4
            END;
            """,
            (year,),
        )
        rows = cur.fetchall()

    return [q for (q,) in rows]


def get_revenue_percentage(year: int, quarter: str) -> float:
    """Return the revenue percentage (as a float) for *year*/*quarter*.

    Quarter must be one of: "first", "second", "third", "fourth" (case-sensitive).
    Raises `ValueError` if the (year, quarter) pair does not exist.
    """

    with _get_conn() as conn:
        cur = conn.execute(
            """
            SELECT revenue_pct FROM revenue_quarterly
            WHERE year = ? AND quarter = ?;
            """,
            (year, quarter),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No revenue data found for year {year}, quarter '{quarter}'.")

    return float(row[0])


__all__ = [
    "list_available_quarters",
    "get_revenue_percentage",
]