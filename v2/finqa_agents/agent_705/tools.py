import sqlite3
from pathlib import Path
from typing import List, Union

# Path to the synthetic database generated in the previous step.  
# The generator stores it under this exact name in the current working directory.
_DB_PATH = Path("synthetic_finance.db")


def _get_connection() -> sqlite3.Connection:
    """Internal helper that returns a read-only sqlite3 connection to the synthetic database."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db file was not found. Run synthetic_db_generator.py first."
        )

    # Opening in URI mode with immutable=1 guarantees the DB is opened read-only, preventing
    # accidental writes from tools or an agent.
    return sqlite3.connect(f"file:{_DB_PATH.as_posix()}?immutable=1", uri=True)


# =============================
#            TOOLS
# =============================

def list_available_ars_years() -> List[int]:
    """Return a sorted Python list with every fiscal year for which a fair-value figure is stored.
    The list is useful for discovering which years can subsequently be queried with
    `get_ars_fair_value_by_year`.
    """
    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT year FROM ars_fair_values ORDER BY year;")
        rows = cur.fetchall()
        return [int(r[0]) for r in rows]
    finally:
        conn.close()


def get_ars_fair_value_by_year(year: Union[int, str]) -> float:
    """Return the fair value (in millions of US dollars) of Auction-Rate Securities (ARS)
    investments for the specified fiscal year.

    Parameters
    ----------
    year : int or str
        The fiscal year you want the ARS fair value for (e.g. 2008).

    Returns
    -------
    float
        The fair value for that year, expressed in millions. If the year is not present,
        the function raises a ValueError.
    """
    # Normalise and validate input year first
    try:
        year_int = int(year)
    except (TypeError, ValueError):
        raise ValueError("Year must be convertible to an integer, e.g. 2008 or '2008'.")

    conn = _get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT fair_value_millions FROM ars_fair_values WHERE year = ?;", (year_int,)
        )
        result = cur.fetchone()
        if result is None:
            raise ValueError(f"No ARS fair-value data available for the year {year_int}.")
        return float(result[0])
    finally:
        conn.close()


__all__ = [
    "list_available_ars_years",
    "get_ars_fair_value_by_year",
]