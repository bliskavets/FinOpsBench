import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Low-level helper (NOT exposed as a tool): open a read-only connection
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    # URI mode with query string `mode=ro` opens the DB read-only. This avoids
    # accidental writes from the agent.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_fair_value_per_share(year: Union[int, str]) -> float:
    """
    Return the fair-value-per-share number (in USD) for the provided fiscal
    *year*.

    Parameters
    ----------
    year : int | str
        The fiscal year whose fair value is requested (e.g. 2012).

    Returns
    -------
    float
        The fair value per share expressed in dollars.
    """
    year_int = int(year)
    conn = _get_connection()
    try:
        cur = conn.execute(
            "SELECT fair_value FROM fair_value_per_share WHERE year = ?;",
            (year_int,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Year {year_int} not found in the database.")
        return float(row[0])
    finally:
        conn.close()

def calculate_percentage_change(old_value: float, new_value: float) -> str:
    """
    Calculate the percentage change from *old_value* to *new_value* and return
    it as a human-readable string rounded to the nearest whole percent.

    Example
    -------
    >>> calculate_percentage_change(23.93, 19.47)
    '-19%'
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage change.")

    raw_pct = (new_value - old_value) / old_value * 100
    rounded_pct = round(raw_pct)
    # Include a plus sign for positive percentages to make the direction clear.
    sign = "" if rounded_pct < 0 else ""  # No explicit plus; align with expected output.
    return f"{sign}{rounded_pct}%"