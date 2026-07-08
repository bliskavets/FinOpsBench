import sqlite3
from typing import List

DB_PATH = "synthetic_finance.db"  # default name created by synthetic_db_generator.py

# ---------------------------------------------------------------------------
# Helper function (internal)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple):
    """Internal helper to execute a SELECT that returns a single scalar."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for params %s" % (params,))
        return row[0]
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools (to be used by the agent)
# ---------------------------------------------------------------------------

def list_available_categories() -> List[str]:
    """
    Return a Python list with the names of all investment categories
    available in the multi_asset_stats table. The order of categories is
    undefined.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute("SELECT category FROM multi_asset_stats;")
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()


def get_market_change_value(category: str) -> int:
    """
    Given an investment category name, return the market change (in millions
    of USD) for that category. The value can be negative.
    Example: get_market_change_value("asset allocation and balanced") -> -6731
    """
    query = "SELECT market_change FROM multi_asset_stats WHERE category = ?;"
    return int(_fetch_single_value(query, (category,)))


def get_fx_impact_value(category: str) -> int:
    """
    Given an investment category name, return the FX (foreign-exchange) impact
    (in millions of USD) for that category. The value can be negative or zero.
    Example: get_fx_impact_value("asset allocation and balanced") -> -3391
    """
    query = "SELECT fx_impact FROM multi_asset_stats WHERE category = ?;"
    return int(_fetch_single_value(query, (category,)))
