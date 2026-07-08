import sqlite3
import os
from typing import Union

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Helper – internal use only (NOT exposed as a tool).
###############################################################################

def _fetch_single_value(query: str, params: tuple) -> Union[int, float]:
    """Internal helper that runs a query expecting a single numeric cell."""
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("No data returned for query")
    return row[0]

###############################################################################
# Public tools – these are the only functions that a reasoning agent will see.
# Each contains a docstring explaining the purpose in plain English.
###############################################################################

def get_annual_lease_obligation(year: str) -> float:
    """
    Return the amount (in millions of dollars) of lease obligations for the
    specified calendar year.  The year should be provided as a four-digit
    string, e.g. "2016".
    """
    query = "SELECT amount_millions FROM lease_obligations WHERE year = ?;"
    return _fetch_single_value(query, (year,))

def get_total_future_commitments(year: str) -> float:
    """
    Return the total future minimum commitments (in millions of dollars) for
    the specified calendar year.  These totals include lease obligations,
    purchase obligations and any other relevant commitments disclosed by the
    company.
    """
    query = "SELECT amount_millions FROM total_commitments WHERE year = ?;"
    return _fetch_single_value(query, (year,))

def calculate_percentage(part: float, whole: float, precision: int = 0) -> str:
    """
    Calculate what percentage the value `part` represents of `whole` and return
    a human-readable string.  The result is rounded to `precision` decimal
    places (0 by default) and a percent sign is appended.  Example output:
    "12%" or "12.3%".
    """
    if whole == 0:
        raise ValueError("Cannot calculate percentage with a zero denominator")
    pct = part / whole * 100
    pct_rounded = round(pct, precision)
    if precision == 0:
        pct_rounded = int(pct_rounded)  # remove trailing .0
    return f"{pct_rounded}%"