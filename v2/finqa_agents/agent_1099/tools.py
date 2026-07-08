import os
import sqlite3
from typing import Tuple, Dict

"""
This file defines a **minimal** yet multi-hop toolset the agent can use to
compute the required metric – the 2005 operating income return for the
"performance and applied coatings" business segment.

The information ultimately lives in the sqlite database created by
`synthetic_db_generator.py`.  Direct SQL access is NOT exposed – instead we
provide small, composable abstractions.  Solving the task therefore requires
calling at least two different tools in sequence (look-up → retrieval → maths).
"""

# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *read-only* sqlite3 connection to the synthetic finance DB."""
    db_path = os.getenv("FINANCE_DB_PATH", "synthetic_finance.db")
    # immutable=1 opens DB in read-only mode (sqlite 3.22+)
    uri = f"file:{db_path}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Public tools (made available to the agent)
# ---------------------------------------------------------------------------

def fetch_segment_id(segment_name: str) -> int:
    """
    Retrieve the internal identifier for a business segment.

    Parameters
    ----------
    segment_name : str
        Exact name of the segment (case insensitive match).

    Returns
    -------
    int
        The unique segment id used inside the finance database.
    """
    query = "SELECT id FROM segments WHERE LOWER(name)=LOWER(?)"
    with _get_connection() as conn:
        cur = conn.execute(query, (segment_name,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"Segment '{segment_name}' not found in database")
    return row[0]


def get_segment_financials(segment_id: int, year: int) -> Dict[str, float]:
    """
    Fetch consolidated net sales and operating (segment) income for a specific
    segment in a given year.

    Returns a dictionary like:
        {"net_sales_millions": 2668.0, "segment_income_millions": 464.0}
    """
    query = (
        "SELECT net_sales_millions, segment_income_millions "
        "FROM financials WHERE segment_id=? AND year=?"
    )
    with _get_connection() as conn:
        cur = conn.execute(query, (segment_id, year))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"Financials for segment_id={segment_id} and year={year} not found"
        )
    return {"net_sales_millions": row[0], "segment_income_millions": row[1]}


def compute_operating_income_return(net_sales_millions: float, segment_income_millions: float) -> float:
    """
    Calculate the operating-income return (a.k.a. margin) as a percentage.

    The formula is:
        (segment_income_millions / net_sales_millions) * 100
    """
    if net_sales_millions == 0:
        raise ZeroDivisionError("Net sales value cannot be zero for ROI computation")
    return (segment_income_millions / net_sales_millions) * 100
