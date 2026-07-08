import os
import sqlite3
from typing import Union

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Internal helpers (NOT exposed as tools to the agent)                        #
###############################################################################

def _fetch_metric(year: int, metric: str) -> float:
    """Internal helper that queries the SQLite DB and returns the metric value.

    Parameters
    ----------
    year : int
        Fiscal year of interest (e.g., 2009)
    metric : str
        Metric name exactly as stored in DB (e.g., "non_interest_revenue").

    Returns
    -------
    float
        The numeric value for the requested metric-year combination.
    """
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{_DB_PATH}'. Did you run the generator?"
        )

    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT value FROM financials WHERE year = ? AND metric = ?;", (year, metric)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for year={year}, metric='{metric}'.")
        return float(row[0])

###############################################################################
# Tools exposed to the agent                                                  #
###############################################################################

def get_non_interest_revenue(year: int) -> float:
    """Return non-interest revenue (in millions of dollars) for the specified year."""
    return _fetch_metric(year, "non_interest_revenue")


def get_total_revenues_net_of_interest_expense(year: int) -> float:
    """Return total revenues net of interest expense (in millions of dollars) for the specified year."""
    return _fetch_metric(year, "total_revenues_net_of_interest_expense")


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> str:
    """Compute `numerator / denominator` as a whole-number percentage, rounded to nearest integer.

    Returns a string with a trailing '%' sign, e.g., "97%"."""
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing percentage.")
    percent = round((float(numerator) / float(denominator)) * 100)
    return f"{percent}%"
