import os
import sqlite3
from typing import List, Tuple

# Environment variable to override database path if needed by the harness
DB_PATH: str = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

###############################################################################
# Internal helpers                                                            #
###############################################################################

def _fetch_one(query: str, params: Tuple) -> Tuple:
    """Run a SELECT that is expected to return **exactly one** row.

    Returns the first row fetched as a tuple.  Raises ValueError otherwise.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No record found for given parameters: %s" % (params,))
        return row
    finally:
        conn.close()


def _fetch_all(query: str, params: Tuple = ()) -> List[Tuple]:
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

###############################################################################
# Public tools                                                                #
###############################################################################

def list_companies() -> List[str]:
    """Return the list of all companies stored in the synthetic database."""
    rows = _fetch_all("SELECT DISTINCT company FROM balance_sheet ORDER BY company;", ())
    return [r[0] for r in rows]


def get_balance_sheet_value(company: str, year: int, line_item: str) -> Tuple[float, str]:
    """Retrieve a *raw* balance-sheet amount for a given company / year / line item.

    The figure is returned **in the currency it is stored in** along with the
    corresponding ISO currency code so that callers can convert if required.

    Args:
        company: Exact company name (case-insensitive match).
        year: Fiscal year (e.g. 2007).
        line_item: Balance-sheet line item (case-insensitive).

    Returns:
        (amount_millions, currency_code)
    """
    amount, currency = _fetch_one(
        """
        SELECT amount_millions, currency
        FROM balance_sheet
        WHERE LOWER(company) = LOWER(?)
          AND fiscal_year = ?
          AND LOWER(line_item) = LOWER(?)
        """,
        (company, year, line_item),
    )
    return float(amount), currency


def get_exchange_rate(currency: str, year: int) -> float:
    """Return the currency → USD exchange rate for a given fiscal year.

    If the requested currency is already USD, the function trivially returns 1.0.
    """
    currency = currency.upper()
    if currency == "USD":
        return 1.0
    rate, = _fetch_one(
        """
        SELECT rate_to_usd
        FROM exchange_rates
        WHERE UPPER(currency) = ?
          AND fiscal_year = ?
        """,
        (currency, year),
    )
    return float(rate)


def convert_to_usd(amount: float, exchange_rate: float) -> float:
    """Convert a monetary amount into USD using the provided FX rate.

    Formula:  amount_in_foreign * rate_to_usd
    """
    return round(amount * exchange_rate, 4)


def calculate_percentage_change(new_value: float, old_value: float) -> float:
    """Calculate percentage change rounded to one decimal place."""
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero – cannot compute percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    return round(pct, 1)

###############################################################################
# Decoy / potentially misleading helpers                                      #
###############################################################################

def get_average_liabilities(company: str) -> float:
    """Return the *average* of total current liabilities across all years.

    This can look tempting but is **not** required to solve the target task.
    """
    rows = _fetch_all(
        """
        SELECT amount_millions, currency, fiscal_year
        FROM balance_sheet
        WHERE LOWER(company) = LOWER(?)
          AND LOWER(line_item) = 'total current liabilities'
        """,
        (company,),
    )
    if not rows:
        raise ValueError("No liability data for company '%s'" % company)
    usd_values = []
    for amt, curr, yr in rows:
        rate = get_exchange_rate(curr, yr)
        usd_values.append(convert_to_usd(amt, rate))
    return round(sum(usd_values) / len(usd_values), 2)
