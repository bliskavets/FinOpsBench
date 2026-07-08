import os
import sqlite3

# Path to the SQLite DB.  Allow override through environment variable so that
# the evaluation harness can point to a temporary location if needed.
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

#######################################################################
# Helper (internal)                                                   #
#######################################################################

def _fetch_single_value(query: str, params: tuple = ()) -> int:
    """Execute *query* and return the first column of the first row as int."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Query returned no result: %s" % query)
    value = int(row[0])
    conn.close()
    return value

#######################################################################
# Public tools                                                        #
#######################################################################


def get_total_future_minimum_rental_payments() -> int:
    """
    Return the total amount (in whole US dollars) of future minimum rental
    payments disclosed by the company.  This corresponds to the *total* row
    in the OperatingLeasePayments table.
    """
    query = """SELECT amount_usd FROM OperatingLeasePayments WHERE fiscal_year = 'total'"""
    return _fetch_single_value(query)


def get_future_minimum_rental_payments_due_after_five_years() -> int:
    """
    Return the portion (in whole US dollars) of future minimum rental payments
    that is due after five years.  This corresponds to the *later_years* row in
    the OperatingLeasePayments table.
    """
    query = """SELECT amount_usd FROM OperatingLeasePayments WHERE fiscal_year = 'later_years'"""
    return _fetch_single_value(query)


__all__ = [
    "get_total_future_minimum_rental_payments",
    "get_future_minimum_rental_payments_due_after_five_years",
]