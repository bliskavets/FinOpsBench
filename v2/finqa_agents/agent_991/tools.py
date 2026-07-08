import sqlite3
from typing import Optional

# Path to the SQLite DB that `synthetic_db_generator.py` creates.
DB_PATH = "synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SELECT that returns a single (possibly NULL) value.
    Returns the value or None if nothing found.
    """
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return row[0]
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Public tool functions – these are the functions the agent will be able to
# call.  Each one contains a concise description in its docstring so that a
# language-model-based agent can understand its purpose.
# ---------------------------------------------------------------------------

def get_operating_cash_flow_target(year: int) -> float:
    """Return Entergy Corporation's operating cash-flow *target* for the given
    year (in billions of dollars).  If the year does not exist, returns None.
    """
    query = "SELECT target_billion FROM cash_flow_targets WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def get_operating_cash_flow_shortfall(year: int) -> float:
    """Return the amount by which actual operating cash flow *fell short* of the
    target in the given year (in millions of dollars).  If the year is not
    present, returns None.
    """
    query = "SELECT shortfall_million FROM cash_flow_shortfalls WHERE year = ?;"
    return _fetch_single_value(query, (year,))


def convert_million_to_billion(amount_in_millions: float) -> float:
    """Convert a monetary amount expressed in *millions* of dollars to *billions*
    of dollars.  For example, 221 (million) becomes 0.221 (billion)."""
    return amount_in_millions / 1000.0


def compute_percentage(part: float, whole: float) -> float:
    """Return `part / whole * 100` – useful for turning two monetary figures into
    a percentage.  The units of *part* and *whole* must be the same (e.g. both
    in billions)."""
    if whole == 0:
        raise ValueError("'whole' must be non-zero to compute a percentage.")
    return (part / whole) * 100
