import sqlite3
import os
from typing import List, Union

"""
This module exposes high-level, human-friendly helpers that let an agent
retrieve the individual data points needed to work out the answer to the
question "what was the aggregate net sales in 2008?".

The helpers wrap the underlying SQLite database created by
`synthetic_db_generator.py`.  They deliberately do NOT expose raw SQL
capabilities so the agent must combine the returned pieces of information via
reasoning steps.
"""

# Default location of the synthetic database.  An agent can override this by
# setting the environment variable SYNTHETIC_FINANCE_DB if necessary.
_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_one(query: str, params: Union[tuple, list] = ()) -> float:
    """Internal helper to execute a query that returns a single numeric value."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Make sure to run the "
            "database generator first."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Requested data not found in database.")
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------

def list_years_with_segment_net_sales() -> List[int]:
    """Return all years for which a *segment* net-sales figure is stored."""
    query = "SELECT year FROM segment_net_sales ORDER BY year;"
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Run the generator first."
        )
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query)
        return [int(r[0]) for r in cur.fetchall()]
    finally:
        conn.close()


def get_segment_net_sales(year: int) -> float:
    """Return the segment's total net sales (in millions of dollars) for the given year."""
    return _fetch_one(
        "SELECT net_sales_million FROM segment_net_sales WHERE year = ?;", (year,)
    )


def get_top5_customer_sales_percentage(year: int) -> float:
    """Return the percentage of segment net sales attributable to the five largest customers for the given year."""
    return _fetch_one(
        "SELECT top5_percent FROM customer_concentration WHERE year = ?;", (year,)
    )
