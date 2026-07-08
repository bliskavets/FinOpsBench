import os
import sqlite3
from typing import Optional

DB_PATH = os.getenv("SYNTHETIC_DB_PATH", "synthetic_finance.db")

#####################################################################
#                       DATABASE HELPER                             #
#####################################################################

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes a SELECT returning a single numeric value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

#####################################################################
#                               TOOLS                               #
#####################################################################

def get_total_contractual_obligations(fiscal_year: int, category: str) -> Optional[float]:
    """
    Return the total contractual cash obligations (in millions) for the given
    category and fiscal year.  Example categories include:
        - "long-term debt"
        - "operating leases"
        - "capital lease obligations"
    If no matching record exists, returns None.
    """
    query = (
        "SELECT total FROM contractual_obligations "
        "WHERE fiscal_year = ? AND LOWER(category) = LOWER(?) LIMIT 1;"
    )
    return _fetch_single_value(query, (fiscal_year, category))


def get_amount_due_in_period(fiscal_year: int, category: str, period_key: str) -> Optional[float]:
    """
    Retrieve the contractual obligation amount (in millions) that is due within
    a specific period for the given category and fiscal year.

    Accepted period_key values:
        - "less_than_1_year"
        - "one_to_three_years"
        - "four_to_five_years"
        - "over_five_years"

    If the key is invalid or the record is missing, returns None.
    """
    if period_key not in {
        "less_than_1_year",
        "one_to_three_years",
        "four_to_five_years",
        "over_five_years",
    }:
        return None

    query = (
        f"SELECT {period_key} FROM contractual_obligations "
        "WHERE fiscal_year = ? AND LOWER(category) = LOWER(?) LIMIT 1;"
    )
    return _fetch_single_value(query, (fiscal_year, category))


def list_available_categories(fiscal_year: int):
    """
    Utility tool that returns a list of all obligation categories available for
    the specified fiscal year. This can help an agent discover valid category
    names before requesting specific amounts.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT DISTINCT category FROM contractual_obligations WHERE fiscal_year = ?;",
        (fiscal_year,),
    )
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]
