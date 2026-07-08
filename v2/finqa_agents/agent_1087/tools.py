import os
import sqlite3
from typing import Optional

# ---------------------------------------------------------------------------
# Configuration helper
# ---------------------------------------------------------------------------

def _get_db_path() -> str:
    """Return path to the SQLite synthetic finance DB.

    The path can be overridden via environment variable SYNTH_FIN_DB_PATH to make
    testing easier, otherwise defaults to the file produced by the generator.
    """
    return os.getenv("SYNTH_FIN_DB_PATH", "synthetic_finance.db")

# ---------------------------------------------------------------------------
# Low-level internal helpers (NOT exposed to the agent)
# ---------------------------------------------------------------------------

def _query_single_value(sql: str, params: tuple) -> Optional[float]:
    """Run a scalar SQL query against the finance DB and return the first column.

    Returns None if the query yields no rows.
    This is an internal helper and is *not* meant to be called directly by the
    agent. All user-facing functionality is provided through the high-level
    tool functions declared below.
    """
    db_path = _get_db_path()
    con = sqlite3.connect(db_path)
    try:
        cur = con.execute(sql, params)
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        con.close()

# ---------------------------------------------------------------------------
# Public tools
# ---------------------------------------------------------------------------


def fetch_closing_price(trade_date_iso: str) -> float:
    """Return the official *closing price* (in USD) of the common stock on a given date.

    Parameters
    ----------
    trade_date_iso : str
        The trade date in ISO format (YYYY-MM-DD) for which the closing price
        should be retrieved.

    Returns
    -------
    float
        The closing price. If no price is found for the supplied date, an
        exception is raised so that an LLM agent can react accordingly.
    """
    price = _query_single_value(
        "SELECT closing_price FROM daily_prices WHERE trade_date = ?;",
        (trade_date_iso,),
    )
    if price is None:
        raise ValueError(f"No closing price found for date {trade_date_iso}")
    return float(price)


def fetch_holders_of_record(record_date_iso: str) -> int:
    """Return the number of *holders of record* for the common stock on a date.

    Parameters
    ----------
    record_date_iso : str
        The record date in ISO format (YYYY-MM-DD).

    Returns
    -------
    int
        The count of holders of record as stored in the synthetic database.
    """
    holders = _query_single_value(
        "SELECT holders_of_record FROM daily_holders WHERE record_date = ?;",
        (record_date_iso,),
    )
    if holders is None:
        raise ValueError(f"No holder information found for date {record_date_iso}")
    return int(holders)


def calculate_market_cap(closing_price: float, holders_of_record: int) -> float:
    """Calculate the *market capitalisation* based on price and holder count.

    The simplistic formula adopted for the synthetic scenario is:

        market_cap = closing_price × holders_of_record

    The result is rounded to two decimal places.
    """
    return round(closing_price * holders_of_record, 2)

# What we want to export when doing `from tools import *`
__all__ = [
    "fetch_closing_price",
    "fetch_holders_of_record",
    "calculate_market_cap",
]