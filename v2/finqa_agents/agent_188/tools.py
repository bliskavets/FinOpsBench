import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Low-level helper (kept private – **not** exposed as a tool to the agent)
# -----------------------------------------------------------------------------

def _get_connection():
    """Return a read-only connection to the synthetic finance database."""
    # uri mode='ro' so that the agent cannot modify the DB even if something
    # goes wrong and it gets direct access to the connection object.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

# -----------------------------------------------------------------------------
# Tools exposed to the agent
# -----------------------------------------------------------------------------

def fetch_revenue_for_year(year: int) -> float:
    """
    Retrieve the revenue figure for the given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2010, 2009, 2008)

    Returns
    -------
    float
        Revenue amount recorded for that year.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT revenue FROM revenue_history WHERE year = ?;", (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No revenue data available for year {year}")
        return float(row[0])

def list_available_revenue_years() -> List[int]:
    """
    Return a sorted list of all fiscal years for which revenue data exists.
    This may help an agent discover which years are queryable.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM revenue_history ORDER BY year ASC;")
        return [int(r[0]) for r in cur.fetchall()]

def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """
    Compute percentage change from `old_value` to `new_value`.

    Formula: ((new - old) / old) * 100

    Returns
    -------
    float
        Percentage change rounded to one decimal place.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when computing percentage change.")
    pct = (new_value - old_value) / old_value * 100
    # Round to one decimal place – this matches typical financial reporting precision
    return round(pct, 1)

def format_as_percentage(value: float) -> str:
    """
    Format a numeric value as a string with one decimal place followed by the percent sign.
    For example, 66.666 becomes "66.7%".
    """
    return f"{round(value, 1)}%"