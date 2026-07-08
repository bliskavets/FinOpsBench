"""tools.py
-----------------
High-level helper functions ("tools") that an agent can invoke to retrieve
information about the company’s share-repurchase activity.  The functions
are purposefully *declarative* – they hide all SQL details so that the agent
has to build a reasoning chain by combining them rather than by issuing raw
queries.

Every tool connects to the local SQLite database created by
`synthetic_db_generator.py` (default name: `synthetic_finance.db`).  The
connection is opened, the requested information is fetched, and then the
connection is closed immediately to avoid keep-alive issues when agents run
in parallel.
"""

from __future__ import annotations

import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"  # same default used by the generator

###############################################################################
# Internal helper – NOT exposed to the agent
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> any:
    """Utility that opens the DB, executes the query and returns the first column
    of the first row.  It purposely *fails loud* if the query yields no rows
    – that surfaces problems quickly during agent runs.
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query.")
        return row[0]

###############################################################################
# Public tools – these are the functions an agent can call
###############################################################################

def list_available_periods() -> List[str]:
    """Return all accounting periods for which share-repurchase data exists.

    Example response: ["October 2018", "November 2018", "December 2018"].
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute("SELECT period FROM share_repurchases ORDER BY id;")
        return [r[0] for r in cur.fetchall()]


def get_total_shares_for_period(period: str) -> int:
    """Given an accounting period (e.g. "October 2018"), return the *total* number
    of shares repurchased during that month.
    """
    return int(
        _fetch_single_value(
            "SELECT shares FROM share_repurchases WHERE period = ?;", (period,)
        )
    )


def get_average_price_for_period(period: str) -> float:
    """Return the *average price paid per share* (in USD) for the specified
    period.  Decimal values are returned as native Python `float`s (e.g.
    66.34).
    """
    return float(
        _fetch_single_value(
            "SELECT average_price FROM share_repurchases WHERE period = ?;",
            (period,),
        )
    )

__all__ = [
    "list_available_periods",
    "get_total_shares_for_period",
    "get_average_price_for_period",
]
