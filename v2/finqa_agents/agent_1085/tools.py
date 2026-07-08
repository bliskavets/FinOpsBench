import sqlite3
from pathlib import Path
from typing import Union, Optional

# ------------------------------------------------------------
# Tools for interacting with the synthetic finance database
# ------------------------------------------------------------
# These helper functions are the ONLY way an agent (or the
# correct_plan.py script) should obtain data that live inside
# the SQLite database.  Direct SQL access is *not* allowed.
#
# All figures for expenses are expressed in *millions of US
# dollars*, exactly as stored in the underlying database.
# ------------------------------------------------------------

# Location of the database file (created by synthetic_db_generator.py)
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"


def _get_connection() -> sqlite3.Connection:
    """Return a *read-only* SQLite connection to the synthetic database."""
    # The URI trick with immutable=1 opens the DB in read-only mode so that
    # tools cannot accidentally modify the data.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)


# ------------------------------
# FUNDAMENTAL DATA EXTRACTION
# ------------------------------

def get_aircraft_fuel_expense_millions(year: int) -> Optional[float]:
    """
    Return the aircraft fuel expense (in **millions of USD**) for the given
    *year* for American's mainline operations.
    If the year is not present in the database, ``None`` is returned.
    """
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT aircraft_fuel_expense_millions
            FROM mainline_fuel_stats
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])


def get_fuel_percentage_of_total_operating_expenses(year: int) -> Optional[float]:
    """
    Return the percentage value (e.g. 33.2 for 33.2%) indicating how much of
    total mainline operating expenses is represented by aircraft fuel for the
    supplied *year*.
    If the year is not in the database, ``None`` is returned.
    """
    with _get_connection() as con:
        cur = con.execute(
            """
            SELECT percent_total_operating_exp
            FROM mainline_fuel_stats
            WHERE year = ?
            """,
            (year,),
        )
        row = cur.fetchone()
    return None if row is None else float(row[0])

# -----------------------------------------------------------------
# Utility helper that *could* be re-used by an agent but is not
# strictly necessary to reach the answer. It is exposed here to show
# how multi-hop reasoning may take place (retrieve parts → compute).
# -----------------------------------------------------------------

def calculate_total_operating_expenses(fuel_expense_millions: Union[int, float], percentage_of_total: Union[int, float]) -> float:
    """
    Deterministically compute the total operating expenses (in millions of
    USD) given:
        • *fuel_expense_millions* – fuel cost in millions $$$
        • *percentage_of_total* – the percentage (e.g. 33.2 for 33.2%) that
          that fuel expense represents out of total operating expenses.
    Formula used:
        total = fuel_expense_millions / (percentage_of_total / 100)
    """
    return float(fuel_expense_millions) / (float(percentage_of_total) / 100.0)
