import sqlite3
from typing import List, Dict

_DEFAULT_DB_PATH = "synthetic_finance.db"

############################################################
# Helper – internal, NOT exposed as a tool
############################################################

def _get_connection(db_path: str = _DEFAULT_DB_PATH):
    """Return an sqlite3 connection to the synthetic finance database."""
    return sqlite3.connect(db_path)

############################################################
# Exposed tools
############################################################

def get_all_business_units(year: int, db_path: str = _DEFAULT_DB_PATH) -> List[str]:
    """
    Return a list with the names of every business unit that has an entry for the
    supplied fiscal year.
    Example
    -------
    >>> get_all_business_units(2003)
    ['Treasury Services', 'Investor Services', ...]
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT business_unit
            FROM BusinessUnitRevenue
            WHERE year = ?
            ORDER BY business_unit ASC;
            """,
            (year,),
        )
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_business_unit_revenue(year: int, business_unit: str, db_path: str = _DEFAULT_DB_PATH) -> float:
    """
    Return the revenue (in millions USD) for a given business unit and fiscal year.
    Raises a ValueError if the record does not exist.
    Example
    -------
    >>> get_business_unit_revenue(2003, 'Treasury Services')
    1927.0
    """
    with _get_connection(db_path) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT revenue
            FROM BusinessUnitRevenue
            WHERE year = ? AND business_unit = ?;
            """,
            (year, business_unit),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No revenue record found for business_unit='{business_unit}' in year={year}."
        )
    return float(row[0])