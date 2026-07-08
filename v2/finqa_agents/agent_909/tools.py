import sqlite3
from decimal import Decimal, ROUND_HALF_UP
from typing import List

DB_PATH = "synthetic_finance.db"  # default path produced by the DB generator


def _fetch_one(query: str, params: tuple):
    """Internal helper to execute a SELECT returning a single scalar value."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database")
    return row[0]


# --------------------------- PUBLIC TOOLS ---------------------------------

def list_available_periods() -> List[str]:
    """
    Return a list of reporting periods for which issuer share-repurchase data is
    available in the database. An agent can inspect the available periods first
    and then decide which period-specific retrieval tools to call next.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT period FROM equity_purchases ORDER BY period;")
    rows = cur.fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_total_shares_purchased(period: str) -> int:
    """
    Given a reporting period (e.g. "10/2/05 to 10/29/05"), return the total
    number of shares purchased by the company during that period.
    """
    query = "SELECT total_shares FROM equity_purchases WHERE period = ?;"
    return _fetch_one(query, (period,))


def get_average_price_paid(period: str) -> float:
    """
    Given a reporting period, return the average price paid per share (in
    USD) for the shares repurchased in that period.
    """
    query = "SELECT avg_price FROM equity_purchases WHERE period = ?;"
    return _fetch_one(query, (period,))


def compute_dollar_value(total_shares: int, avg_price: float) -> int:
    """
    Utility tool that multiplies `total_shares` by `avg_price` and rounds the
    result to the nearest whole dollar, replicating the rounding convention
    used in financial reports. Returns the estimated dollar value as an
    integer.
    """
    value = (Decimal(total_shares) * Decimal(str(avg_price))).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP
    )
    return int(value)
