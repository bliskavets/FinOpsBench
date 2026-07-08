import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple, column: int = 0) -> Optional[float]:
    """Internal helper to execute a read-only SQL query that must return a single row.
    Returns the value in the requested column or None if no rows were found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[column]


# ----------------------------- PUBLIC TOOLS ----------------------------- #

def get_total_shares_repurhased(report_date: str) -> Optional[float]:
    """Return the cumulative number of common shares (in millions) the company had
    repurchased as of the given report_date (ISO format e.g. "2010-10-30").
    The figure is expressed in *millions* of shares, mirroring the source data.
    """
    query = (
        "SELECT total_shares_mil FROM repurchase_summary "
        "WHERE report_date = ? LIMIT 1;"
    )
    return _fetch_single_value(query, (report_date,))


def get_total_amount_spent_on_repurchase(report_date: str) -> Optional[float]:
    """Return the cumulative amount (in millions of US dollars) the company has
    spent buying back its common stock as of the specified report_date
    (ISO format string). The figure is expressed in *millions of dollars*.
    """
    query = (
        "SELECT total_spent_mil FROM repurchase_summary "
        "WHERE report_date = ? LIMIT 1;"
    )
    return _fetch_single_value(query, (report_date,))


def get_remaining_authorization(report_date: str) -> Optional[float]:
    """Return the remaining dollar amount (in millions) that the Board has
    authorized for share repurchases but which had not yet been used as of
    report_date. This value is *not* needed to compute the average price but
    can be useful for broader analyses of the program’s capacity.
    """
    # This demo DB does not store the remaining authorization value, therefore we
    # always return None. In a real implementation this would query a table that
    # logs such figures.
    return None