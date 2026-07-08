import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to execute a query that should return a single row with one
    numeric column. Returns the integer value or None if not found. The helper
    makes sure the database connection is closed after the query.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


# -----------------------------  TOOLS  -------------------------------------

def get_net_revenue(year: int) -> Optional[int]:
    """Return the net revenue (in millions USD) for the given *year*.

    Example usage:
        >>> get_net_revenue(2015)
        1666

    The value is retrieved from the synthetic_finance.db SQLite database.
    If the year is not present, the function returns ``None``.  The agent can
    use this tool to fetch the 2014 and 2015 figures separately and then
    compute the year-over-year change itself.
    """
    query = (
        "SELECT amount FROM financial_metrics "
        "WHERE year = ? AND metric = 'net revenue' LIMIT 1;"
    )
    return _query_single_value(query, (year,))


__all__ = [
    "get_net_revenue",
]