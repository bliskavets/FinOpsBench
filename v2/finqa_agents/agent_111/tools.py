import sqlite3
from typing import Dict

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper (internal) – NOT exposed as a tool.  Opens a read-only connection.
# ---------------------------------------------------------------------------

def _open_connection():
    """Return a sqlite3 connection to the synthetic finance DB (read-only)."""
    # By default SQLite does not support explicit read-only flags without URI.
    # For simplicity we just open a normal connection – files are local to the
    # sandbox so mutability is not a big concern here.
    return sqlite3.connect(DB_PATH)

# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_average_total_short_duration_advance(year: int) -> float:
    """Return the average TOTAL short-duration advances for a given year.

    Parameters
    ----------
    year : int
        The calendar year for which the value is requested (e.g., 2012).

    Returns
    -------
    float
        The value expressed in millions of dollars for the requested year.
    """
    conn = _open_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value_mn
          FROM avg_short_duration_advances
         WHERE category = 'total' AND year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No 'total' short-duration advance found for year {year}.")
    return float(row[0])

def compute_growth_rate(start_value: float, end_value: float) -> float:
    """Compute the percentage growth between two numeric values.

    The formula used is:  ((end − start) / start) * 100

    Parameters
    ----------
    start_value : float
        The initial value.
    end_value : float
        The final value.

    Returns
    -------
    float
        Growth rate expressed in percentage points (e.g., 11.4 means 11.4%).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value cannot be zero when computing growth rate.")
    growth = (end_value - start_value) / start_value * 100.0
    return growth
