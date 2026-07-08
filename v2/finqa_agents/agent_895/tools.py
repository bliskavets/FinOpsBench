import sqlite3
from datetime import datetime, date
from typing import List, Dict, Tuple

DB_PATH = "synthetic_finance.db"  # default name used by generator

# ---------------------------------------------------------------------------
# Helper – internal only
# ---------------------------------------------------------------------------

def _open_conn(db_path: str = DB_PATH):
    """Open a read-only connection to the SQLite file."""
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# Public tool functions – these are the ONLY surface exposed to the agent
# ---------------------------------------------------------------------------

def get_share_repurchases_for_month(year: int, month: int) -> List[Dict]:
    """
    Return a list with information about share-repurchase periods that overlap
    the provided calendar month.

    Args:
        year (int): four-digit calendar year (e.g. 2012)
        month (int): calendar month (1-12)

    Returns:
        A list of dictionaries. For each repurchase period that overlaps the
        month, a dictionary with the following keys is returned:
            {
              'period_start': str (YYYY-MM-DD),
              'period_end':   str (YYYY-MM-DD),
              'shares_purchased': int,
              'average_price_per_share': float
            }
    """
    first_day = date(year, month, 1)
    # compute last day of month naïvely
    if month == 12:
        last_day = date(year + 1, 1, 1)
    else:
        last_day = date(year, month + 1, 1)

    conn = _open_conn()
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Period overlaps the month if (period_start < last_day) AND (period_end >= first_day)
    cur.execute(
        """
        SELECT period_start, period_end, shares_purchased, average_price_per_share
        FROM share_repurchases
        WHERE period_start < ? AND period_end >= ?
        """,
        (last_day.isoformat(), first_day.isoformat()),
    )
    rows = cur.fetchall()
    conn.close()

    result = []
    for r in rows:
        result.append({
            'period_start': r['period_start'],
            'period_end': r['period_end'],
            'shares_purchased': r['shares_purchased'],
            'average_price_per_share': r['average_price_per_share'],
        })
    return result


def calculate_total_value_millions(shares: int, average_price_per_share: float, rounding: int = 1) -> float:
    """
    Calculate the dollar value (in millions) of a share-repurchase block.

    The result is rounded to the specified number of decimal places so that an
    agent receives the same formatting as the disclosure (e.g. 128.4).
    """
    value_mn = shares * average_price_per_share / 1_000_000
    return round(value_mn, rounding)


# A convenience wrapper that produces the *aggregate* total value for every
# period overlapping the specified month. Splits the task into two hops when
# combined with the helpers above.

def total_monthly_repurchased_value(year: int, month: int, rounding: int = 1) -> float:
    """
    Compute the combined value (in millions) of all share repurchases that took
    place during the specified calendar month.
    """
    rows = get_share_repurchases_for_month(year, month)
    total_value = 0.0
    for r in rows:
        total_value += r['shares_purchased'] * r['average_price_per_share'] / 1_000_000
    return round(total_value, rounding)

# Expose names that the agent can import
__all__ = [
    'get_share_repurchases_for_month',
    'calculate_total_value_millions',
    'total_monthly_repurchased_value',
]