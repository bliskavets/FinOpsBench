"""tools.py
==============
A minimal set of *abstracted* helper functions ("tools") that an external
reasoning agent can invoke to obtain information required to answer the
question:
    "What was cash used by investing activities in 2010 (in millions)?"

The tools purposefully expose **only** higher-level, semantically meaningful
operations – there is **no** direct SQL interface.  An agent must combine one
or more tool calls together with its own "brain" (reasoning steps) to arrive
at the final answer.

Current database schema (created by ``synthetic_db_generator.py``)
-----------------------------------------------------------------
Table: investing_activity
    year                 INTEGER PRIMARY KEY
    net_cash_used_mil    REAL   -- value *used* (positive number means cash
                                   out-flow) expressed in millions of USD

Note: We purposefully include more than one way to reach the target.  An agent
can either retrieve the desired year directly, or it can retrieve the *later*
year together with the inter-year change and then deduce the earlier year by
simple arithmetic.  The latter path requires two tool calls (multi-hop).
"""

import sqlite3
from typing import Dict, List

_DB_PATH = "synthetic_finance.db"  # default location

######################################################################
# Utility (internal)
######################################################################

def _query_db(query: str, params: tuple = ()):
    """Internal helper to execute a read-only query and return the rows."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

######################################################################
# EXPOSED TOOLS (the functions below are what the agent can call)
######################################################################

def get_investing_cash_used(year: int) -> float:
    """Return **net cash used** in investing activities for a specific year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2010).

    Returns
    -------
    float
        Net cash used (in *millions* of dollars).  The number is positive for
        a cash out-flow.
    """
    rows = _query_db(
        "SELECT net_cash_used_mil FROM investing_activity WHERE year = ?;",
        (year,),
    )
    if not rows:
        raise ValueError(f"No data for year {year} in investing_activity table.")
    return rows[0][0]


def list_available_investing_years() -> List[int]:
    """Return a sorted list of all fiscal years for which investing-activity
    data is available in the database."""
    rows = _query_db("SELECT year FROM investing_activity ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_change_in_investing_cash_used(year_later: int, year_earlier: int) -> float:
    """Return the *increase* (positive number) or *decrease* (negative number)
    in net cash used for investing activities between two years.

    Essentially:  value(year_later) – value(year_earlier)
    The agent can use this together with another tool call to compute the
    unknown year.
    """
    val_later = get_investing_cash_used(year_later)
    val_earlier = get_investing_cash_used(year_earlier)
    return val_later - val_earlier


######################################################################
# Convenience arithmetic helpers (still counted as distinct tool calls)
######################################################################

def subtract(a: float, b: float) -> float:
    """Return *a − b*.  Provided as a trivial arithmetic helper so that an
    agent may chain tool calls instead of doing the math internally (thereby
    increasing the hop-count)."""
    return a - b


def add(a: float, b: float) -> float:
    """Return *a + b*.  Another arithmetic helper for symmetry."""
    return a + b
