import sqlite3
from pathlib import Path
from typing import List, Dict

# tools.py
# --------
# A thin, domain-specific layer on top of the Sqlite database created by
# `synthetic_db_generator.py`.  The tools deliberately expose ONLY the bits of
# information that are useful for answering questions about option-pricing
# assumptions.  Direct SQL access is *not* provided.
#
# All tools assume the database file lives in the same directory as this module
# and is called `synthetic_finance.db`.  This keeps the signatures of the tools
# clean (no need to pass a connection object around).

_DB_PATH = Path(__file__).with_name("synthetic_finance.db")

###############################################################################
# Internal helpers (not exposed as tools)
###############################################################################

def _fetch_single_value(year: int, assumption_name: str) -> float:
    """Fetch a single numeric value from the option_assumptions table."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected the database 'synthetic_finance.db' to exist alongside tools.py. "
            "Run synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()

    cur.execute(
        """
        SELECT value
          FROM option_assumptions
         WHERE year = ?
           AND assumption_name = ?
        """,
        (year, assumption_name),
    )
    row = cur.fetchone()

    conn.close()

    if row is None:
        raise ValueError(
            f"No entry found for assumption '{assumption_name}' in year {year}."
        )

    return float(row[0])

###############################################################################
# Public tool functions
###############################################################################

def get_expected_volatility_for_year(year: int) -> float:
    """Return the expected volatility assumption (in %) for the specified year."""
    return _fetch_single_value(year, "expected_volatility")


def list_years_with_available_assumption(assumption_name: str) -> List[int]:
    """Return a sorted list of fiscal years for which the given assumption exists."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected the database 'synthetic_finance.db' to exist alongside tools.py. "
            "Run synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()

    cur.execute(
        """
        SELECT DISTINCT year
          FROM option_assumptions
         WHERE assumption_name = ?
        ORDER BY year
        """,
        (assumption_name,),
    )

    years = [int(row[0]) for row in cur.fetchall()]
    conn.close()
    return years


def list_available_assumptions_for_year(year: int) -> List[str]:
    """Return the list of assumption names stored for the given fiscal year."""
    if not _DB_PATH.exists():
        raise FileNotFoundError(
            "Expected the database 'synthetic_finance.db' to exist alongside tools.py. "
            "Run synthetic_db_generator.py first."
        )

    conn = sqlite3.connect(str(_DB_PATH))
    cur = conn.cursor()

    cur.execute(
        """
        SELECT assumption_name
          FROM option_assumptions
         WHERE year = ?
        ORDER BY assumption_name
        """,
        (year,),
    )

    assumptions = [row[0] for row in cur.fetchall()]
    conn.close()
    return assumptions
