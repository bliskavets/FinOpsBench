import sqlite3
from typing import Tuple

DB_PATH = "synthetic_finance.db"  # Path where the synthetic_db_generator creates the DB


def _fetch_single_amount(date_iso: str, category: str) -> int:
    """Internal helper to fetch a single amount from the DB (in dollars)."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
        FROM restricted_cash_balances
        WHERE as_of_date = ? AND category = ?
        """,
        (date_iso, category),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data for date={date_iso} & category={category}")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools available to the agent
# ---------------------------------------------------------------------------

def get_funds_deposited_in_insurance_trusts(date_iso: str) -> int:
    """
    Return the dollar amount (integer) of funds deposited in insurance trusts that 
    are classified as restricted cash for the given date. Example date format: "2006-07-01".
    """
    return _fetch_single_amount(date_iso, "funds_deposited_in_insurance_trusts")


def get_total_restricted_cash(date_iso: str) -> int:
    """
    Return the total restricted cash balance (integer dollars) for the given date.
    Example date format: "2006-07-01".
    """
    return _fetch_single_amount(date_iso, "total")


def calculate_percentage(part: int, whole: int, rounding: str = "round") -> str:
    """
    Given a numerator (part) and denominator (whole) return human-readable percentage string
    like "81%".  The *rounding* parameter can be one of:
    - "round"  : standard mathematical rounding to nearest integer
    - "floor"  : round down
    - "ceil"   : round up
    """
    if whole == 0:
        raise ValueError("Whole cannot be zero when computing percentage")

    ratio = part / whole * 100

    if rounding == "floor":
        pct = int(ratio // 1)
    elif rounding == "ceil":
        pct = int(-(-ratio // 1))  # ceiling for positive numbers
    else:  # default "round"
        pct = int(round(ratio))

    return f"{pct}%"