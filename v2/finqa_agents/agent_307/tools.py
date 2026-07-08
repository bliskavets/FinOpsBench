import sqlite3
from typing import Optional

"""
A collection of high-level helper tools that an autonomous agent can invoke in
order to recover the data required to calculate the fair value (i.e. price per
share) of Hologic common stock that was issued in the AEG acquisition.

Each tool is intentionally scoped so that the agent needs to perform several
calls and do a small amount of reasoning / arithmetic on its own.  Direct SQL
queries are hidden from the agent; instead, we expose very small, friendly
Python wrappers that already embody the correct SQL and return clean Python
objects.

For every tool we include a concise docstring so that a language model can pick
up the correct semantics from the natural language description.
"""

_DB_PATH = "synthetic_finance.db"  # default location; can be overridden in every call

# ---------------------------------------------------------------------------
# Internal helpers – NOT meant to be called by the agent directly
# ---------------------------------------------------------------------------

def _execute_single_value_query(sql: str, params: tuple, db_path: str) -> Optional[float]:
    """Run a query that is expected to return exactly one row with one column."""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# ---------------------------------------------------------------------------
# Publicly exposed TOOLS (these will be visible for the agent)
# ---------------------------------------------------------------------------

def get_shares_issued_for_deal(acquisition_name: str, db_path: str = _DB_PATH) -> int:
    """Return the number of common shares issued by Hologic for the specified acquisition.

    Parameters
    ----------
    acquisition_name : str
        A human-readable identifier for the acquisition (case insensitive match).
    db_path : str, optional
        Path to the SQLite database.  The default points to the synthetic DB
        created by synthetic_db_generator.py.
    Returns
    -------
    int
        Total number of shares that were issued.
    """
    sql = """SELECT shares_issued FROM acquisition_equity_details \
             WHERE LOWER(acquisition_name) = LOWER(?) LIMIT 1;"""
    result = _execute_single_value_query(sql, (acquisition_name,), db_path)
    if result is None:
        raise ValueError(f"No data found for acquisition: {acquisition_name}")
    return int(result)


def get_total_equity_value_thousands(acquisition_name: str, db_path: str = _DB_PATH) -> float:
    """Return the aggregate fair value (in thousands USD) of the shares issued.

    The numbers stored in the database follow the convention used in the 10-K
    footnote, i.e. dollar figures are expressed "in thousands".  The caller is
    responsible for converting the figure to full dollar units if necessary.
    """
    sql = """SELECT equity_value_usd_k FROM acquisition_equity_details \
             WHERE LOWER(acquisition_name) = LOWER(?) LIMIT 1;"""
    result = _execute_single_value_query(sql, (acquisition_name,), db_path)
    if result is None:
        raise ValueError(f"No data found for acquisition: {acquisition_name}")
    return float(result)


def thousands_to_units(amount_in_thousands: float) -> float:
    """Convert a figure that is expressed in thousands of dollars to plain dollars."""
    return amount_in_thousands * 1_000


def round_to_single_decimal(value: float) -> float:
    """Round a numeric value to one decimal place (helper for formatting answers)."""
    return round(value, 1)
