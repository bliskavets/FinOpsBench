"""tools.py

High-level helper functions for interacting with the synthetic_finance.db
SQLite database.  These helpers deliberately expose only domain concepts
that are useful for financial-analysis questions while hiding the raw SQL
schema from the agent.  Each function can be called independently by an
LLM-based agent.
"""

import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"


def _execute_scalar(query: str, params: Union[tuple, list] = ()) -> Union[int, float]:
    """Internal helper – execute a SELECT that returns a single value."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
    if row is None:
        raise ValueError("No result returned for query: %s" % query)
    return row[0]


# ---------------------------------------------------------------------------
# Public tools callable by an agent
# ---------------------------------------------------------------------------

def list_available_segments() -> List[str]:
    """Return a list with the IDs of all business segments present in the database."""
    query = "SELECT DISTINCT segment_id FROM segment_sales ORDER BY segment_id;"
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query)
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_segment_net_sales(segment_id: str, year: int) -> int:
    """Return net sales (in millions of dollars) for the given business segment and year."""
    query = (
        "SELECT net_sales_millions FROM segment_sales "
        "WHERE segment_id = ? AND year = ?;"
    )
    return int(_execute_scalar(query, (segment_id, year)))


def get_sales_share_top_customers(segment_id: str, year: int, top_n: int) -> float:
    """Return the percentage of net sales (0-100) accounted for by the top-N customers
    of the specified segment in the specified year.
    """
    query = (
        "SELECT share_pct FROM customer_sales_share "
        "WHERE segment_id = ? AND year = ? AND top_n = ?;"
    )
    return float(_execute_scalar(query, (segment_id, year, top_n)))
