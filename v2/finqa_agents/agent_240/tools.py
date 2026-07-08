import sqlite3
from typing import List, Union
import os

"""
High-level helper functions ("tools") for the agent to query the synthetic
finance database created by `synthetic_db_generator.py`.

All tools hide the underlying SQL and expose a clean Python interface so that
an agent is forced to reason about *what* information it needs instead of *how*
exactly to retrieve it from the database.

The tools purposely cover only a subset of the available information.  In order
to obtain the final answer an agent will have to chain calls (e.g. request the
average rent for two different years and then perform its own arithmetic).
"""

# By default we assume the DB lives in the same directory and has this name.
DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

#######################################################################
# Internal util – not exposed to the agent directly
#######################################################################

def _fetch_single_value(query: str, params: tuple) -> Union[float, int]:
    """Utility that executes a SELECT returning a single row / single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]

#######################################################################
# Public tools
#######################################################################

def get_average_rent_psf(year: int) -> float:
    """Return the average annual rent per square foot for the provided year.

    Parameters
    ----------
    year : int
        Calendar year (e.g. 2005).
    Returns
    -------
    float
        Average annual rent (USD per square foot) for that year.
    """
    return float(
        _fetch_single_value(
            "SELECT avg_rent_psf FROM warehouse_rent_stats WHERE year = ?", (year,)
        )
    )

def get_occupancy_rate(year: int) -> float:
    """Return the occupancy rate (percentage) for the provided year.

    Although not required for the final answer, this information may help an
    agent build broader context or act as a distractor.
    """
    return float(
        _fetch_single_value(
            "SELECT occupancy_rate FROM warehouse_rent_stats WHERE year = ?", (year,)
        )
    )

def list_available_years() -> List[int]:
    """Return a sorted list of all years for which data exists in the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM warehouse_rent_stats ORDER BY year ASC")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
