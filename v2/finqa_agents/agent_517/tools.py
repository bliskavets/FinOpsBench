import sqlite3
from typing import List

_DB_PATH = "synthetic_finance.db"

# -------------------------------------------------------------
# Low-level internal helper (hidden from the agent’s tool list)
# -------------------------------------------------------------

def _query_single_value(year: int) -> int:
    """Internal helper that returns the long-term debt amount (in thousands)
    for a given year.  Raises KeyError if the year is not found.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_k FROM LongTermDebtMaturities WHERE year = ?;", (year,)
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise KeyError(f"Year {year} not found in LongTermDebtMaturities table")
    return int(row[0])

# -------------------------------------------------------------
# Public tools – these will be exposed to the agent
# -------------------------------------------------------------

def list_available_debt_years() -> List[int]:
    """Return a sorted list of calendar years for which long-term debt payment
    information (amount in thousands) is available."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT year FROM LongTermDebtMaturities ORDER BY year ASC;")
    years = [int(r[0]) for r in cur.fetchall()]
    conn.close()
    return years


def get_debt_payment_in_thousands(year: int) -> int:
    """Return the long-term debt payment amount (already expressed in
    thousands of dollars) for the specified calendar year."""
    return _query_single_value(year)


def sum_numbers(numbers: List[int]) -> int:
    """Utility tool that takes a list of integers and returns their sum.
    The agent can use this to aggregate multiple yearly amounts into a
    cumulative figure."""
    return sum(numbers)
