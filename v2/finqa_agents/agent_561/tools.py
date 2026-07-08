import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")

############################
# Primary tools for agent. #
############################

def get_goodwill_balance(year: int) -> int:
    """
    Retrieve the goodwill & intangible assets balance (in thousands of dollars)
    recorded at October 31 of the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year that ends on October 31 (e.g., 2010, 2011).

    Returns
    -------
    int
        Balance in thousands of dollars for the requested year.

    Usage example (pseudocode for the agent):
        balance_2010 = get_goodwill_balance(2010)
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT balance_thousands FROM goodwill_balances WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No balance stored for fiscal year {year}.")
    return row[0]

def subtract(minuend: int, subtrahend: int) -> int:
    """
    Compute a simple arithmetic difference between two numeric values.

    Given two integers X and Y, returns X - Y.  The agent can use this after
    fetching individual balances for two years to calculate the net change.

    Parameters
    ----------
    minuend : int
        The value from which another value (the subtrahend) will be subtracted.
    subtrahend : int
        The value that will be subtracted from the minuend.

    Returns
    -------
    int
        Result of the subtraction (minuend – subtrahend).
    """
    return minuend - subtrahend
