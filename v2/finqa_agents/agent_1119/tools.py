"""tools.py
A collection of high-level helper functions ("tools") that an agent can invoke
in order to reason about Entergy Arkansas Inc.'s net revenue figures stored in
`synthetic_finance.db`.

Each tool hides the low-level SQL details.  The set of tools has been designed
so that no single call directly answers the target question; instead, the
agent needs to compose several calls (at least two hops).
"""

from __future__ import annotations

import os
import sqlite3
from typing import List

DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

def _open_db():
    """Internal helper – open a read-only connection to the sqlite file."""
    # We open the DB in read-only mode so tools cannot mutate data.
    uri = f"file:{DB_PATH}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools – these will be exposed to the agent.
# ---------------------------------------------------------------------------

def list_available_net_revenue_years() -> List[int]:
    """Return a sorted list of fiscal years for which net-revenue data exists."""
    with _open_db() as conn:
        cur = conn.execute("SELECT year FROM net_revenue ORDER BY year ASC;")
        years = [row[0] for row in cur.fetchall()]
    return years


def get_net_revenue_for_year(year: int) -> float:
    """Return Entergy Arkansas Inc.'s net revenue (in millions of USD) for `year`."""
    with _open_db() as conn:
        cur = conn.execute(
            "SELECT amount FROM net_revenue WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No net-revenue information available for year {year}.")
    return float(row[0])


def calculate_difference(value_new: float, value_old: float) -> float:
    """Return `value_new` minus `value_old`, rounded to one decimal place."""
    return round(value_new - value_old, 1)
