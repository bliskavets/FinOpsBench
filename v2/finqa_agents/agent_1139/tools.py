import os
import sqlite3
from typing import List

"""tools.py
Human-readable, task-oriented helper functions that wrap the underlying
SQLite database (``synthetic_finance.db``) created by *synthetic_db_generator.py*.
The agent will be provided with these tools and must chain them together to
answer the question: "What is the net change in interest rate instruments from
2017 to 2018?"

The design goal is to require the agent to perform at least **two hops**:
1. Retrieve the 2018 fair-value impact for the specified instrument.
2. Retrieve the 2017 fair-value impact for the same instrument.
3. Use the arithmetic helper to compute the net change (hop #3).

No tool exposes raw SQL or unrestricted database access.
"""

# ---------------------------------------------------------------------------
# Internal utilities (not exposed to the agent)
# ---------------------------------------------------------------------------

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _query_single_value(query: str, params: tuple):
    """Internal helper to fetch a single float value from the database."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data found for parameters: %s" % (params,))
        return float(row[0])
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Public tools (visible to the agent)
# ---------------------------------------------------------------------------

def get_fair_value_for_instrument(instrument_type: str, fiscal_year: int) -> float:
    """
    Return the fair-value impact (in millions) for a given *instrument_type*
    (e.g., "interest rate instruments", "commodity instruments", etc.)
    recorded at the fiscal year-end that falls in *fiscal_year*.

    Parameters
    ----------
    instrument_type : str
        The descriptive name of the instrument category.
    fiscal_year : int
        The four-digit fiscal year (e.g., 2018, 2017).

    Returns
    -------
    float
        The reported fair-value impact for that instrument/type/year.
    """
    query = (
        "SELECT fair_value_mv FROM instrument_var "
        "WHERE instrument_type = ? AND strftime('%Y', report_date) = ?"
    )
    return _query_single_value(query, (instrument_type.lower(), str(fiscal_year)))


def subtract(value_new: float, value_old: float) -> float:
    """
    Compute the arithmetic difference *value_new - value_old* rounded to one
    decimal place.

    This abstraction forces the agent to call a separate tool for basic
    arithmetic, thereby creating an additional reasoning step.
    """
    return round(value_new - value_old, 1)


# Optional helper which might be useful for exploration but is **not** strictly
# needed to solve the task.

def list_instruments() -> List[str]:
    """Return a list of all distinct instrument types present in the database."""
    query = "SELECT DISTINCT instrument_type FROM instrument_var ORDER BY instrument_type;"
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query)
        return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()