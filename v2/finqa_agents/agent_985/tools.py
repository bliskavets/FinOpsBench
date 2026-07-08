import sqlite3
import os

DB_PATH = os.environ.get("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

############################
# Low-level DB access helper
############################

def _get_connection():
    """Internal helper – opens a read-only connection to the synthetic DB."""
    # The URI disables write operations – an extra safety measure so that tools remain read-only.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)

######################
# Exposed tool 1
######################

def get_msrs_balance(year: int) -> float:
    """Return the amount (in billions of dollars) of Mortgage Servicing Rights (MSRS) reported
    on Citigroup's consolidated balance sheet for the specified year (e.g. 2008 or 2007).

    Parameters
    ----------
    year : int
        Fiscal year for which the MSRS balance is requested.

    Returns
    -------
    float
        MSRS amount in billions of USD for the given year.
    """
    query = "SELECT amount_billion FROM msrs_balance_sheet WHERE year = ?"
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(query, (year,))
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No MSRS data for year {year} in database")
        return float(row[0])

######################
# Exposed tool 2
######################

def calculate_ratio(numerator: float, denominator: float) -> float:
    """Compute the ratio between two numeric values and round the result to two decimal places.
    Primarily intended to compute MSRS(2008) / MSRS(2007).

    Example
    -------
    >>> calculate_ratio(5.7, 8.4)
    0.68
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator is zero – cannot divide by zero.")
    return round(numerator / denominator, 2)

######################
# Irrelevant distraction tool (could tempt the agent)
######################

def get_hybrid_instruments_difference(year: int) -> float:
    """Return the difference (in billions of USD) between aggregate unpaid principal and
    aggregate fair value for certain hybrid financial instruments classified as long-term debt.
    Included for realism; it is NOT needed to answer the MSRS question.
    """
    # Hard-coded realistic looking data to make the environment noisier.
    mapping = {
        2008: 1.9,   # unpaid principal exceeds fair value by 1.9bn
        2007: -0.46, # fair value exceeds unpaid principal by 0.46bn (negative indicates excess fair value)
    }
    if year not in mapping:
        raise ValueError("Year outside available hybrid instruments data")
    return mapping[year]
