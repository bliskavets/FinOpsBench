import sqlite3
from functools import lru_cache
import os

# Default location for the database (can be overridden via environment variable)
DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

#####################################################################
# Low-level internal helper ( NOT exposed to the agent )
#####################################################################
@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached connection to the SQLite database."""
    return sqlite3.connect(DB_PATH)

#####################################################################
# Public tools – every function below is a TOOL that an agent may call
#####################################################################

def get_region_gross_margin_millions(region: str, year: int) -> float:
    """
    Retrieve the gross margin (in millions of USD) earned by the given region
    for a particular year.

    Parameters
    ----------
    region : str
        Geographic region name. Case-insensitive, spaces allowed (e.g. "north america").
    year : int
        The fiscal year (e.g. 2001).

    Returns
    -------
    float
        Gross margin expressed in millions of USD.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT gross_margin_million
          FROM region_gross_margin
         WHERE lower(region) = lower(?) AND year = ?
        """,
        (region, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No gross-margin data found for region '{region}' in {year}.")
    return float(row[0])


def get_region_margin_percent(region: str, year: int) -> float:
    """
    Retrieve the gross-margin percentage for the given region and fiscal year.

    Parameters
    ----------
    region : str
        Geographic region (case-insensitive).
    year : int
        Fiscal year.

    Returns
    -------
    float
        Gross margin as a percentage of revenue (e.g. 25.0 means 25%).
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT margin_percent
          FROM region_gross_margin
         WHERE lower(region) = lower(?) AND year = ?
        """,
        (region, year),
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No margin-percent data found for region '{region}' in {year}.")
    return float(row[0])