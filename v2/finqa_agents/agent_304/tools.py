import sqlite3
from typing import Optional

# Default location for the database that the generator scripts create
DB_PATH = "synthetic_finance.db"

###############################################################################
#                            DATABASE HELPERS                                  #
###############################################################################

def _fetch_single_value(query: str, params: tuple, column: int = 0) -> Optional[float]:
    """Internal helper to run a parameterised SELECT that returns one row/column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[column]

###############################################################################
#                                   TOOLS                                     #
###############################################################################

def get_unrecognized_total_cost(report_date: str) -> Optional[float]:
    """
    Given a report_date in the format "YYYY-MM-DD", return the total unrecognized
    compensation cost (in billions) related to unvested stock awards recorded on
    that date.
    """
    query = "SELECT total_cost_billion FROM unrecognized_compensation WHERE report_date = ?"
    return _fetch_single_value(query, (report_date,))


def get_unrecognized_recognition_period(report_date: str) -> Optional[float]:
    """
    Given a report_date, return over how many years (weighted-average) the above
    total cost is expected to be recognised.
    """
    query = "SELECT recognition_period_years FROM unrecognized_compensation WHERE report_date = ?"
    return _fetch_single_value(query, (report_date,))


def compute_annual_unrecognized_cost(total_cost_billion: float, recognition_period_years: float) -> float:
    """
    Compute the annual expected unrecognized compensation cost, in billions.
    Formula:
        annual_cost = total_cost_billion / recognition_period_years
    The result is *not* rounded so that callers can decide the required
    precision.
    """
    if recognition_period_years == 0:
        raise ValueError("Recognition period cannot be zero.")
    return total_cost_billion / recognition_period_years
