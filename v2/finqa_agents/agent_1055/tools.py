"""tools.py
A small set of **abstractions** that allow an agent to retrieve the
information needed to answer the question about Marathon Oil’s capital-lease
obligations.

The agent is **not** given direct SQL access – instead it must decide which of
these high-level tools to call and in what order.

All tools work against the sqlite database created by `synthetic_db_generator.
py` (default file name: `synthetic_finance.db`).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import List, Tuple, Dict, Any

_DB_PATH = Path("synthetic_finance.db")

###############################################################################
# Internal helper – NOT exposed to the agent
###############################################################################

def _fetchall(query: str, params: Tuple[Any, ...] | None = None):
    """Run *query* against the finance database and return all rows."""
    if params is None:
        params = ()
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.execute(query, params)
        return cur.fetchall()

###############################################################################
# Public tools (visible to the agent)
###############################################################################

def list_capital_lease_obligations_by_year() -> List[Tuple[str, int]]:
    """Return the undiscounted minimum capital-lease obligations (in millions).

    The result is a list of `(year_bucket, obligation_mil)` tuples.  The
    *year_bucket* strings are the same labels that appear in the disclosure
    (e.g. "2009", "2010", …, "later years").
    """
    rows = _fetchall("SELECT year, obligation_mil FROM lease_capital ORDER BY year")
    # Convert obligation to int for safety (sqlite returns int already)
    return [(year, int(amount)) for year, amount in rows]


def get_total_capital_lease_obligations() -> int:
    """Return the *total* undiscounted minimum capital-lease obligations.

    Internally the figure is calculated by summing all rows in the underlying
    table; the aggregation is done here so the agent can obtain the amount in
    a single hop if it prefers.
    """
    (total,) = _fetchall("SELECT SUM(obligation_mil) FROM lease_capital")[0]
    return int(total)


def get_footnote_amount(item: str) -> int | None:
    """Retrieve the amount (in millions) for a specific foot-note entry.

    Example use-cases:
        • `get_footnote_amount("assets_under_construction_2008")`

    The function returns `None` if the *item* is not found.
    """
    rows = _fetchall(
        "SELECT amount_mil FROM footnote_amounts WHERE item = ?", (item,)
    )
    if not rows:
        return None
    return int(rows[0][0])
