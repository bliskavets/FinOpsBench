"""tools.py
-------------
High-level helper functions ("tools") that the agent can call in order to
retrieve information required to answer questions about the supplemental
savings plan.  The tools deliberately expose *only* the specific data needed
by the task and hide the underlying SQL implementation details.  This forces
an agent to chain several tool invocations (multi-hop) to arrive at the final
answer.

Each public function is a *tool* and therefore must:
  • have a clear, human-readable name;
  • contain a docstring describing its behaviour, inputs and outputs;
  • be side-effect free.

NOTE: The SQLite database is expected to live in the same directory as this
file under the name ``synthetic_finance.db`` (as per the generator script).
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

###############################################################################
# Internal helpers (NOT exposed as tools)
###############################################################################

def _get_connection() -> sqlite3.Connection:  # pragma: no cover
    """Return a *read-only* SQLite connection to the finance database."""
    # The URI trick enforces read-only mode so an agent cannot modify the DB.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True, check_same_thread=False)


def _query_single_value(query: str, params: tuple = ()):
    """Run a SQL query that is expected to return a single scalar value."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query.")
        return row[0]


def _query_column(query: str, params: tuple = ()) -> List:
    """Run a SQL query that returns a single column (multiple rows)."""
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        return [r[0] for r in cur.fetchall()]

###############################################################################
#                       PUBLIC TOOLS (agent-visible)                         #
###############################################################################

def list_available_supplemental_years() -> List[int]:
    """Return every *calendar year* for which supplemental-plan expense data
    exists in the system.

    Output:
        A list of integers, e.g. ``[2008, 2009, 2010]``.
    """
    return _query_column(
        "SELECT year FROM supplemental_plan_expenses ORDER BY year ASC;"
    )


def get_supplemental_expense_for_year(year: int) -> float:
    """Return the expense amount (in millions of USD) for the supplemental
    plan corresponding to the specified *year*.

    Args:
        year: The calendar year of interest (e.g. ``2009``).

    Returns:
        The numeric amount expressed in *millions* (``float``).  For example,
        ``0.7`` means 0.7 million USD.
    """
    return float(
        _query_single_value(
            "SELECT amount_million FROM supplemental_plan_expenses WHERE year = ?;",
            (year,),
        )
    )
