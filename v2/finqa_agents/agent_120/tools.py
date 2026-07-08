import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

######################
# Helper / internal  #
######################

def _fetch_single_value(query: str, params: tuple):
    """Execute a SQL query that should return a single row, single column."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Expected SQLite DB at {DB_PATH}, but it does not exist. Did you run the generator?"
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for provided parameters.")
    return row[0]

#############################################
# Public tools available to the agent/model #
#############################################

def get_net_sales(year: int) -> float:
    """
    Return total net sales (in millions) for the specified fiscal year.
    Example use: get_net_sales(2002) -> 1735.9
    """
    query = "SELECT net_sales FROM income_statement WHERE year = ?"
    return _fetch_single_value(query, (year,))


def get_income_before_interest_and_taxes(year: int) -> float:
    """
    Return Income Before Interest and Taxes (EBIT) (in millions) for the given fiscal year.
    Example use: get_income_before_interest_and_taxes(2002) -> 145.3
    """
    query = "SELECT ebit FROM income_statement WHERE year = ?"
    return _fetch_single_value(query, (year,))


def calculate_percentage(numerator: float, denominator: float, precision: int = 2) -> float:
    """
    Compute (numerator / denominator) * 100 and round to the specified number of
    decimal places.  This is a generic mathematical helper that can be reused
    for margin calculations.
    Example: calculate_percentage(145.3, 1735.9, precision=0) -> 8.0
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero.")
    result = (numerator / denominator) * 100
    return round(result, precision)
