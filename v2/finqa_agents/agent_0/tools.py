import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

############################################################
# Helper – internal use only (NOT exposed as a tool)
############################################################

def _fetch_one(query: str, params: tuple):
    """Internal helper that runs a SELECT and returns a single scalar result."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no rows for params %s" % (params,))
    return row[0]

############################################################
# Public tools available for the agent
############################################################

def get_interest_expense_change(year: int, libor_move_bp: int) -> float:
    """
    Return the amount (in millions of USD) by which the company's annual interest
    expense would change if LIBOR moved by a given number of basis points during
    the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2009).
    libor_move_bp : int
        Magnitude of the LIBOR shift expressed in basis points (e.g., 100).

    Returns
    -------
    float
        The change in annual interest expense (positive for an increase, negative
        for a decrease) expressed in *millions* of U.S. dollars.
    """
    query = (
        "SELECT expense_change_millions "
        "FROM interest_expense_sensitivity "
        "WHERE year = ? AND libor_move_bp = ?"
    )
    return float(_fetch_one(query, (year, libor_move_bp)))


def convert_millions_to_ten_thousand_units(amount_millions: float) -> int:
    """
    Convert an amount expressed in millions of dollars to the unit used in the
    question/answer dataset—namely, tens of thousands of dollars.

    For example, 1.0 million USD  -> 100 (because 1,000,000 / 10,000 = 100).

    Parameters
    ----------
    amount_millions : float
        The dollar amount expressed in millions of USD.

    Returns
    -------
    int
        The same amount expressed in units of $10,000, rounded to the nearest
        integer.
    """
    return int(round(amount_millions * 100))

############################################################
# Distraction tool (not needed for the correct plan)
############################################################

def list_available_years() -> list:
    """
    Return a list of fiscal years for which LIBOR sensitivity data exists.
    This tool is *not* required to answer the question but is provided to make
    the environment richer and potentially more confusing for inefficient
    agents.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT year FROM interest_expense_sensitivity ORDER BY year")
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years
