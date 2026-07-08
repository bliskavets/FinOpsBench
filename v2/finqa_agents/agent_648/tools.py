import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility that opens the DB, executes the query expecting a single row / single
    column result and returns it as a float (or None if no row)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            return None
        return float(row[0])
    finally:
        conn.close()


# ---- MAIN TOOLS THE AGENT CAN USE ------------------------------------------------

def get_price_paid_millions(company_name: str) -> Optional[float]:
    """Return the purchase price (in millions USD) that was paid for the first equity
    investment found in the given company name. If the company is not found or no
    investment record exists, returns None."""
    query = (
        "SELECT ei.price_million FROM equity_investments ei "
        "JOIN companies c ON c.company_id = ei.company_id "
        "WHERE c.name = ? LIMIT 1;"
    )
    return _fetch_single_value(query, (company_name,))


def get_stake_percentage(company_name: str) -> Optional[float]:
    """Return the stake percentage (e.g. 26 for 26%) that was purchased in the first
    equity investment record for the given company name. If the company is not
    found or no investment record exists, returns None."""
    query = (
        "SELECT ei.stake_percent FROM equity_investments ei "
        "JOIN companies c ON c.company_id = ei.company_id "
        "WHERE c.name = ? LIMIT 1;"
    )
    return _fetch_single_value(query, (company_name,))


def calculate_total_enterprise_value(price_million: float, stake_percent: float) -> float:
    """Calculate the implied total enterprise value (in millions) from the purchase
    price paid for a given equity stake percentage.

    Formula: enterprise_value = price_paid / (stake_percent / 100).
    """
    if stake_percent == 0:
        raise ValueError("Stake percent cannot be zero.")
    return price_million / (stake_percent / 100.0)