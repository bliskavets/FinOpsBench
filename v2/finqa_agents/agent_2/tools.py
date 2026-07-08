import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # The DB is created by synthetic_db_generator.py


def _get_connection():
    """Internal helper that returns a read-only connection to the SQLite DB."""
    # uri mode enables opening the database read-only so that tools cannot modify it
    return sqlite3.connect(f"file:{_DB_PATH}?mode=ro", uri=True)


# ----------------------------- PUBLIC TOOLS ---------------------------------

def get_aircraft_fuel_expense_mil(year: int) -> Optional[float]:
    """
    Return the aircraft fuel expense (in millions of USD) for the specified year.
    If the year is not present in the database, the function returns `None`.
    Example usage:
        >>> get_aircraft_fuel_expense_mil(2018)
        9896.0
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT aircraft_fuel_expense_mil
            FROM   fuel_consumption
            WHERE  year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


def get_fuel_expense_percent_of_total(year: int) -> Optional[float]:
    """
    Return the percentage that aircraft fuel expense represents of total operating
    expenses for the specified year.
    The value is expressed as a percentage (e.g. 23.6 means 23.6%).
    If the year is not present, the function returns `None`.
    Example usage:
        >>> get_fuel_expense_percent_of_total(2018)
        23.6
    """
    with _get_connection() as conn:
        cur = conn.execute(
            """
            SELECT percent_total_operating_expenses
            FROM   fuel_consumption
            WHERE  year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None


__all__ = [
    "get_aircraft_fuel_expense_mil",
    "get_fuel_expense_percent_of_total",
]