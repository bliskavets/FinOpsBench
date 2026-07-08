import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

############################################################
# Helper (not exposed)                                    #
############################################################

def _fetch_single_value(query: str, params: Tuple) -> float:
    """Internal helper that executes a query expected to return
    a single row with a single numeric column.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No data returned for query: %s" % query)
        return float(row[0])

############################################################
# Public tools                                            #
############################################################

def get_available_years() -> List[int]:
    """Return a list with the years for which commercial participation
    data is available."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM commercial_participations ORDER BY year")
        return [int(r[0]) for r in cur.fetchall()]


def get_commercial_participations_amount(year: int) -> float:
    """Return the amount (in billions) of commercial commitments that are
    reported net of participations, assignments and syndications for the
    specified *year*."""
    query = "SELECT amount_billion FROM commercial_participations WHERE year = ?"
    return _fetch_single_value(query, (year,))


def compute_change_in_participations(new_year: int, previous_year: int) -> float:
    """Compute the change (new_year minus previous_year) in commercial
    commitments **net of participations** expressed in billions.
    The result is rounded to one decimal place to mimic typical financial
    presentation."""
    amount_new = get_commercial_participations_amount(new_year)
    amount_old = get_commercial_participations_amount(previous_year)
    return round(amount_new - amount_old, 1)
