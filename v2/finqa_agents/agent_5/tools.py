import sqlite3
from typing import Optional

# Path for the minimal synthetic database generated in step 2.
# The correct_plan.py (created in the next step) as well as any agent
# should make sure that this database file exists **before** importing
# and calling the tools.  If you follow the instructions and run
# synthetic_db_generator.py first, the file below will be present.
DB_PATH = "./synthetic_finance.db"


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to execute a SELECT that is expected to return
    exactly one row with one numeric column.  Returns None if no row is
    found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]


# ---------------------------------------------------------------------------
# Public tools that can be called by the agent
# ---------------------------------------------------------------------------

def get_fair_value_for_loans_held_for_sale(year: str) -> float:
    """
    Return the *fair value* (in billions of dollars) of loans held-for-sale
    that are carried at LOCOM for the specified year.

    Parameters
    ----------
    year : str
        The fiscal year of interest (e.g., "2009", "2010").  Only the
        four-digit year is required; the function handles the mapping to
        the underlying date (December 31).

    Returns
    -------
    float
        Fair value for the given year.  Raises a ValueError if the year
        cannot be found in the database.
    """
    value = _fetch_single_value(
        "SELECT fair_value FROM loans_held_for_sale WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No fair value data found for year {year}.")
    return value


def compute_percentage_growth(old_value: float, new_value: float) -> float:
    """
    Compute percentage growth from *old_value* to *new_value*.

    Formula: ((new_value − old_value) / old_value) × 100

    The function does **not** perform any rounding so that the caller can
    decide the exact presentation format later.
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute growth rate.")
    return (new_value - old_value) / old_value * 100.0
