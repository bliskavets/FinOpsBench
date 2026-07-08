import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_snapshot(date_str: str) -> Tuple[float, float]:
    """Internal helper – fetch (amount_billion, percentage_of_total)
    for the provided ISO date (e.g. '2014-12-31').
    If the date is not found, raises ValueError.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_billion, percentage_of_total
        FROM home_equity_snapshot
        WHERE snapshot_date = ?
        """,
        (date_str,),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No snapshot available for date {date_str}.")

    return float(row[0]), float(row[1])


# ------------------------------------------------------------------
# Public tools exposed to the agent
# ------------------------------------------------------------------

def get_home_equity_amount_billion(date: str) -> float:
    """Return the size (in billions) of the home-equity loan portfolio
    as of the specified date (ISO format YYYY-MM-DD)."""
    amount, _ = _fetch_snapshot(date)
    return amount


def get_home_equity_percentage_of_total(date: str) -> float:
    """Return what percentage of the total loan portfolio the home-equity
    loan portfolio represents on the specified date (ISO format)."""
    _, pct = _fetch_snapshot(date)
    return pct


def calculate_total_portfolio_billion(amount_billion: float, percentage_of_total: float) -> float:
    """Given an amount (in billions) that represents *percentage_of_total* %
    of the total loan portfolio, compute and return the total loan
    portfolio (in billions).

    Formula: total = amount / (percentage / 100).
    """
    if percentage_of_total == 0:
        raise ValueError("Percentage can not be zero when computing total portfolio size.")
    return amount_billion / (percentage_of_total / 100.0)