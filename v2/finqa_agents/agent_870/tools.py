import os
import sqlite3
from typing import List, Tuple

# -----------------------------------------------------------------------------
# tools.py – Data-access helpers the agent can invoke.
# -----------------------------------------------------------------------------
# The agent is NOT allowed to query the database directly.  Instead it may call
# the whitelisted helper functions below.  Each helper hides the SQL layer and
# exposes only the exact slices of data that are useful (or seemingly useful)
# for the task at hand.
# -----------------------------------------------------------------------------

DEFAULT_DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Internal helper to open a read-only SQLite connection."""
    # The URI mode query parameter makes the connection read-only so that agents
    # cannot modify the database state even if they tried to.
    uri_path = f"file:{DEFAULT_DB_PATH}?mode=ro"
    return sqlite3.connect(uri_path, uri=True)


# -----------------------------------------------------------------------------
# Primary tools (actually needed to solve the problem)
# -----------------------------------------------------------------------------

def list_all_long_term_debt_years() -> List[int]:
    """
    Return a sorted list of fiscal years for which the company has scheduled
    long-term debt maturities.  The values are extracted from the database that
    stores the disclosure table inside the scenario.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM long_term_debt_maturities ORDER BY year")
        rows = cur.fetchall()
    return [r[0] for r in rows]


def get_long_term_debt_maturity_amount(year: int) -> float:
    """
    Given a fiscal year, return the amount (in USD millions) of long-term debt
    scheduled to mature in that year.  If the year is not present, the function
    raises a ValueError.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM long_term_debt_maturities WHERE year = ?",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No long-term debt maturity information found for year {year}.")
    return float(row[0])


# -----------------------------------------------------------------------------
# Auxiliary / decoy tools (not strictly needed but available).  These are added
# to make the environment a bit more realistic and to introduce potential
# distractions for the agent.
# -----------------------------------------------------------------------------

def get_total_long_term_debt_between(start_year: int, end_year: int) -> float:
    """
    Return the total amount of long-term debt maturing between (inclusive)
    start_year and end_year.  Useful for aggregate analyses, but *not strictly*
    required to answer the current question.
    """
    if end_year < start_year:
        raise ValueError("end_year must be greater than or equal to start_year")

    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT SUM(amount_millions)
            FROM long_term_debt_maturities
            WHERE year BETWEEN ? AND ?
            """,
            (start_year, end_year),
        )
        row = cur.fetchone()
    return float(row[0]) if row and row[0] is not None else 0.0


def get_average_coupon_rate():
    """
    Return a placeholder average coupon rate for the company's outstanding
    notes.  This information is *irrelevant* to the current comparison between
    2021 and 2022 maturities but may look tempting to an agent.
    """
    # The scenario text does not provide enough information to compute a real
    # average coupon, so we return a constant that is not useful for the task.
    return 2.65
