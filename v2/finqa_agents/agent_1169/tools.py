import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple) -> Optional[int]:
    """Internal helper to run a query that returns a single integer value.
    Returns None if no row is found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_gain_trading_days(year: int) -> Optional[int]:
    """
    Return the number of trading days on which the firm recorded market-risk-related gains
    for the specified calendar year.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2009).

    Returns
    -------
    Optional[int]
        The count of gain days, or None if the year is not present in the database.
    """
    query = """
        SELECT gain_days
        FROM daily_market_risk_summary
        WHERE year = ?
    """
    return _query_single_value(query, (year,))


def get_loss_trading_days(year: int) -> Optional[int]:
    """
    Return the number of trading days on which the firm recorded market-risk-related losses
    for the specified calendar year.

    Parameters
    ----------
    year : int
        The calendar year (e.g., 2009).

    Returns
    -------
    Optional[int]
        The count of loss days, or None if the year is not present in the database.
    """
    query = """
        SELECT loss_days
        FROM daily_market_risk_summary
        WHERE year = ?
    """
    return _query_single_value(query, (year,))


def get_total_trading_days(year: int) -> Optional[int]:
    """
    Return the total number of trading days recorded in the database for the specified year.
    Although this information is not strictly necessary to answer the target question,
    it may help an agent to sanity-check partial results.
    """
    query = """
        SELECT total_trading_days
        FROM daily_market_risk_summary
        WHERE year = ?
    """
    return _query_single_value(query, (year,))