import sqlite3
from pathlib import Path
from typing import List, Tuple, Union

# -----------------------------------------------------------------------------
# tools.py – A toolbox the agent can rely on to reason about the scenario.
# -----------------------------------------------------------------------------
# IMPORTANT:  All interaction with the underlying SQLite database must happen
# through these helper functions.  The database file is expected to be located
# in the same directory as this module and to be named ``synthetic_finance.db``.
# Every function contains a concise doc-string so the agent can understand its
# purpose without seeing the implementation details.
# -----------------------------------------------------------------------------

_DB_FILENAME = "synthetic_finance.db"
_DB_PATH = Path(__file__).resolve().parent / _DB_FILENAME

# Utility ---------------------------------------------------------------------

def _run_query(query: str, params: Union[Tuple, List] = ()):  # type: ignore
    """Internal helper – execute *read-only* SQL and return all fetched rows."""
    conn = sqlite3.connect(_DB_PATH.as_posix())
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

# Public tools ----------------------------------------------------------------

def list_years_with_interest_income() -> List[int]:
    """Return all years for which we have recorded interest-income figures."""
    rows = _run_query("SELECT year FROM interest_income ORDER BY year ASC;")
    return [r[0] for r in rows]


def get_interest_income(year: int) -> float:
    """Return the interest-income amount (in millions) for the specified year.

    Parameters
    ----------
    year : int
        Fiscal year to retrieve.
    """
    rows = _run_query(
        "SELECT amount FROM interest_income WHERE year = ?;",
        (year,),
    )
    if not rows:
        raise ValueError(f"No interest-income data for year {year}.")
    return float(rows[0][0])


def compute_percentage_change(new_value: float, old_value: float, digits: int = 1) -> float:
    """Return the percentage change from *old_value* to *new_value*.

    A positive result means growth, a negative result means decline.  The result
    is rounded to the specified number of *digits* after the decimal point.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute a percentage change from zero.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, digits)
