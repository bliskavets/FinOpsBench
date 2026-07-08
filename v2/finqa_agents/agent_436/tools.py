import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location used by generator

# ---------------------------------------------------------------------------
# Low-level helper (kept private – not part of the public tool set)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Utility to fetch a single scalar from the DB and return it."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]

# ---------------------------------------------------------------------------
# Public tool functions exposed to the agent
# ---------------------------------------------------------------------------

def fetch_shares_outstanding(plan_category: str) -> Optional[int]:
    """
    Return the number of shares of common stock to be issued upon exercise of
    outstanding options, warrants and rights for the given plan category.
    Example:
        fetch_shares_outstanding("equity compensation plans approved by security holders")
        -> 15563666
    """
    q = """
        SELECT shares_outstanding
        FROM equity_compensation
        WHERE plan_category = ?
    """
    value = _fetch_single_value(q, (plan_category.lower(),))
    if value is None:
        return None
    return int(value)


def fetch_weighted_avg_exercise_price(plan_category: str) -> Optional[float]:
    """
    Return the weighted-average exercise price of outstanding stock options for
    the specified plan category.
    Example:
        fetch_weighted_avg_exercise_price("equity compensation plans approved by security holders")
        -> 9.70
    """
    q = """
        SELECT weighted_avg_ex_price
        FROM equity_compensation
        WHERE plan_category = ?
    """
    value = _fetch_single_value(q, (plan_category.lower(),))
    if value is None:
        return None
    return float(value)


def compute_plan_dollar_value(shares: int, exercise_price: float) -> float:
    """
    Compute the total dollar value of an equity compensation plan by multiplying
    the number of shares by the weighted-average exercise price.
    The result is returned in absolute dollars (not millions).
    Example:
        compute_plan_dollar_value(15_563_666, 9.70) -> 150967560.2
    """
    return shares * exercise_price


def convert_to_millions(amount: float, round_to: int = 1) -> float:
    """
    Convert a dollar amount to millions of dollars and round to the specified
    number of decimal places (default 1).
    Example:
        convert_to_millions(150967560.2) -> 151.0
    """
    return round(amount / 1_000_000, round_to)
