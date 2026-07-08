import sqlite3
from pathlib import Path

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

#######################################################################
# Helper – internal use only                                           #
#######################################################################

def _get_connection():
    """Return a read-only SQLite connection to the finance database."""
    # Using URI to enforce read-only mode (SQLite feature)
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

#######################################################################
# Public tools                                                         #
#######################################################################

def get_fuel_expense_musd(year: int) -> float:
    """
    Retrieve aircraft fuel expense (in millions USD) for a specified year.

    Arguments
    ---------
    year : int
        The calendar year of interest.

    Returns
    -------
    float
        Total aircraft fuel expense in millions of USD for the requested year.
    """
    q = "SELECT fuel_expense_musd FROM fuel_expense WHERE year = ?;"
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No fuel-expense data found for year {year}.")
    return float(row[0])


def one_cent_price_increase_cost_musd(forecast_year: int) -> float:
    """
    Obtain the forecasted incremental cost (in millions USD) that corresponds
    to a *one-cent-per-gallon* increase in jet-fuel price for the given year.

    The function looks up the pre-computed sensitivity stored in the database
    (table `forecast_sensitivity`) where units == "1 cent/gal".

    Parameters
    ----------
    forecast_year : int
        The fiscal/calendar year for which the sensitivity is provided.

    Returns
    -------
    float
        Incremental aircraft-fuel cost, in millions USD.
    """
    q = (
        "SELECT impact_musd FROM forecast_sensitivity "
        "WHERE year = ? AND units = '1 cent/gal';"
    )
    with _get_connection() as con:
        cur = con.cursor()
        cur.execute(q, (forecast_year,))
        row = cur.fetchone()
    if row is None:
        raise ValueError(
            f"No one-cent price-increase sensitivity data for year {forecast_year}."
        )
    return float(row[0])


def calculate_percentage(numerator: float, denominator: float) -> float:
    """
    Utility tool that returns the ratio `numerator / denominator * 100`.

    It is intended to help an agent convert raw monetary values into a
    percentage, separating retrieval of numerical facts from arithmetic.

    Parameters
    ----------
    numerator : float
        The part value.
    denominator : float
        The whole value against which the percentage is calculated.

    Returns
    -------
    float
        Percentage value (not rounded).
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is zero.")
    return (numerator / denominator) * 100.0
