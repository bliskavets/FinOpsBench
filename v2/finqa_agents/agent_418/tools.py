import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################################
# Tool 1
############################################

def get_receivables_collected(year: int) -> float:
    """
    Retrieve the total cash collected from receivables for a given fiscal year
    expressed in billions of USD.

    Parameters
    ----------
    year : int
        Fiscal year-end (e.g., 2011).

    Returns
    -------
    float
        Amount collected from receivables in *billions* of USD.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_billion FROM receivables_collected WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No receivables data found for year {year}.")
    return float(row[0])


############################################
# Tool 2
############################################

def compute_quarterly_cash_flow(annual_receivables_billion: float, turns_per_year: float = 4.0) -> float:
    """
    Given an annual receivables amount (in billions) and an assumed turnover
    rate (inventory/receivables turns per year), compute the expected cash
    inflow in the *next* quarter.

    Logic
    -----
    If receivables turn over `turns_per_year` times annually, the average
    balance converted to cash each quarter is simply:

        annual_receivables / turns_per_year

    The result is rounded to one decimal place to match common reporting
    precision.
    """
    if turns_per_year <= 0:
        raise ValueError("turns_per_year must be positive")
    return round(annual_receivables_billion / turns_per_year, 1)
