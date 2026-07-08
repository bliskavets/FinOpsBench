import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

# ----------------------------------------------------------------------------
# Helper (internal) -- **not** meant to be called by the agent directly.
# ----------------------------------------------------------------------------

def _query_db(query: str, params: Tuple = ()):
    """Internal helper that runs a read-only query against the SQLite DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows

# ----------------------------------------------------------------------------
# Public tools – these are the only functions the agent will be able to use.
# ----------------------------------------------------------------------------

def fetch_fair_value_for_year(year: int) -> float:
    """
    Return the fair-value-per-option (in USD) that Visa recorded for the
    specified fiscal year.
    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2015).

    Returns
    -------
    float
        Fair value per option granted for the given year. Example: 12.04
    """
    rows = _query_db(
        "SELECT fair_value_per_option FROM option_pricing WHERE year = ?;",
        (year,),
    )
    if not rows:
        raise ValueError(f"No pricing information for year {year}.")
    return rows[0][0]


def list_years_with_pricing() -> List[int]:
    """
    Return a sorted list of years for which fair-value-per-option data exists
    in the database.  Mostly useful to help the agent discover what years are
    available before requesting individual values.
    """
    rows = _query_db("SELECT year FROM option_pricing;")
    years = sorted(r[0] for r in rows)
    return years


def compute_percent_change(old_value: float, new_value: float) -> float:
    """
    Compute the percent change from `old_value` to `new_value`.

    The result is returned as a raw float (e.g. 24.7 for a 24.7% increase).
    The caller can format it as desired.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return (new_value - old_value) / old_value * 100


# ----------------------------------------------------------------------------
# Distractor / supplemental tools (these do NOT help directly with the answer).
# ----------------------------------------------------------------------------

def get_average_fair_value(years: List[int]) -> float:
    """Return the average fair-value-per-option over a list of years."""
    if not years:
        raise ValueError("'years' list must not be empty.")
    values = [fetch_fair_value_for_year(y) for y in years]
    return sum(values) / len(values)
