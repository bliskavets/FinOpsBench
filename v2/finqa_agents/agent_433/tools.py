"""tools.py
-----------------------------------------------------------------------
A minimal set of abstractions on top of the SQLite database produced by
`synthetic_db_generator.py`.  These tools are the **only** interface the
agent will have for retrieving information that is necessary to answer

    "What was the average approximate vested performance share units from
     2011 to 2013?"

The tools purposefully expose just enough functionality to allow an agent
(or the reference `correct_plan.py`) to obtain the data in more than one
hop:

1. `list_years_with_vested_units()` – discover which fiscal years exist in
   the database (first hop).
2. `get_vested_units_for_year(year)` – fetch the vested-unit figure for a
   single year found in step 1 (second hop, repeated per year).
3. `compute_average(numbers)` – convenience utility that calculates the
   arithmetic mean of a list of numbers, rounded to one decimal place
   (third hop).

No direct SQL access is exposed to the agent – the database connection is
completely hidden inside the tool implementations.
-----------------------------------------------------------------------
"""

import sqlite3
from statistics import mean
from typing import List

_DB_PATH = "synthetic_finance.db"  # default path used by the generator


# --------------------------------------------------------------------
# Helper – internal connection manager (NOT exposed as a tool)
# --------------------------------------------------------------------

def _get_connection(path: str = _DB_PATH):
    """Return a read-only SQLite connection to the synthetic DB."""
    # SQLite URI with immutable flag ensures read-only mode for safety.
    uri = f"file:{path}?mode=ro"
    return sqlite3.connect(uri, uri=True)


# --------------------------------------------------------------------
# Public tools
# --------------------------------------------------------------------

def list_years_with_vested_units() -> List[int]:
    """Return a sorted list of fiscal years that have vested-units data.

    Example
    -------
    >>> list_years_with_vested_units()
    [2011, 2012, 2013]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT year FROM performance_share_units
            ORDER BY year
            """
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_vested_units_for_year(year: int) -> int:
    """Given a fiscal year, return the vested performance share units.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2012).

    Returns
    -------
    int
        The vested performance share units for the specified year.

    Raises
    ------
    KeyError
        If the year is not present in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT vested_units
            FROM performance_share_units
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise KeyError(f"No vested-unit data for year {year}.")
    return row[0]


def compute_average(values: List[int]) -> float:
    """Compute the arithmetic mean of a list of numeric values.

    The result is rounded to one decimal place to match reporting
    conventions in the scenario description.
    """
    if not values:
        raise ValueError("'values' list must not be empty.")
    return round(mean(values), 1)
