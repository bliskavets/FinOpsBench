import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# Helper utilities (internal – **not** exposed as tools)
# -----------------------------------------------------------------------------
_DB_FILE = "synthetic_finance.db"  # the generator always writes here by default


def _query_single_value(sql: str, params: Tuple) -> int:
    """Internal helper that runs a SELECT returning a single INTEGER."""
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("Query returned no results for params=%s" % (params,))
        return int(row[0])
    finally:
        conn.close()


# -----------------------------------------------------------------------------
# Public tools (visible to the agent)
# -----------------------------------------------------------------------------

def get_asset_retirement_obligation(year: int) -> int:
    """Return the *asset retirement obligation* amount (in millions) for a given
    fiscal year.

    Params
    ------
    year : int
        The fiscal year (e.g. 2007, 2008).

    Returns
    -------
    int
        The obligation amount in *millions* for the requested year.
    """
    sql = """
        SELECT amount_mn
        FROM asset_retirement_obligations
        WHERE year = ?
    """
    return _query_single_value(sql, (year,))


def add_two_numbers(a: int, b: int) -> int:
    """Simple arithmetic helper that returns *a + b*.

    This seemingly trivial tool forces a second hop so that the agent has to
    retrieve each obligation value first and then perform a separate addition
    step to get the final total.
    """
    return a + b


def list_available_years() -> List[int]:
    """Return a list of fiscal years for which asset-retirement data exists.

    This tool may look helpful but is **not required** to answer the current
    question; it exists to introduce an additional, potentially distracting
    branch in the reasoning space.
    """
    sql = "SELECT year FROM asset_retirement_obligations ORDER BY year"
    conn = sqlite3.connect(_DB_FILE)
    try:
        cur = conn.cursor()
        return [int(row[0]) for row in cur.execute(sql)]
    finally:
        conn.close()