import sqlite3
from typing import List
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

# -----------------------------------------------------------------------------
# Helper for internal DB access (not exposed as a tool)
# -----------------------------------------------------------------------------

def _query_single_value(query: str, params: tuple = ()) -> int:
    """Run a SELECT that is expected to return exactly one row with one column.
    Returns the integer value.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' not found. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No result returned from query")
        return int(row[0])
    finally:
        conn.close()

# -----------------------------------------------------------------------------
# Public tools that an agent can call
# -----------------------------------------------------------------------------


def list_all_obligation_categories() -> List[str]:
    """Return a list with the names of all contractual-obligation categories.
    The list includes the aggregated 'total' row as well.
    """
    query = "SELECT category FROM contractual_obligations ORDER BY id;"
    if not DB_PATH.exists():
        return []
    conn = sqlite3.connect(DB_PATH)
    try:
        return [row[0] for row in conn.execute(query)]
    finally:
        conn.close()


def get_category_total(category_name: str) -> int:
    """Return the total amount (all maturities) for a given obligation category.
    Example categories: 'purchase obligations', 'operating leases', 'total', …
    """
    query = "SELECT total FROM contractual_obligations WHERE lower(category)=lower(?);"
    return _query_single_value(query, (category_name,))


def get_overall_contractual_total() -> int:
    """Return the sum of all contractual obligations (the value from the 'total' row)."""
    return get_category_total("total")


def compute_percentage(numerator: int, denominator: int, digits: int = 1) -> float:
    """Utility tool: calculate numerator / denominator * 100 and round.

    Although this calculation can be performed without a tool, providing it makes
    multi-hop reasoning explicit: an agent needs to collect raw numbers first
    and then transform them via a dedicated function.
    """
    if denominator == 0:
        raise ValueError("Denominator cannot be zero when computing a percentage")
    ratio = (numerator / denominator) * 100
    return round(ratio, digits)
