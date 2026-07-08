import sqlite3
from typing import List, Union
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

###############################################################
#                           TOOLS                            #
###############################################################

def list_available_categories(year: int) -> List[str]:
    """
    Return a list of all line-item categories stored in the synthetic
    finance database for the specified fiscal year.  This helper exists so
    that an agent – which does *not* see the underlying table – can first
    discover which categories are present before drilling down to a
    particular one.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT category
            FROM   nonrecurring_fair_value_changes
            WHERE  year = ?
            ORDER  BY category ASC;
            """,
            (year,),
        )
        rows = cur.fetchall()
        return [row[0] for row in rows]
    finally:
        conn.close()

def get_amount_for_category(year: int, category: str) -> Union[int, float, None]:
    """
    Fetch the *absolute* amount (in millions of USD) that was reported in the
    non-recurring fair-value change disclosure for the given fiscal `year`
    and `category`.  If the pair does not exist, the function returns
    `None`.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount
            FROM   nonrecurring_fair_value_changes
            WHERE  year = ? AND category = ?;
            """,
            (year, category),
        )
        row = cur.fetchone()
        return None if row is None else row[0]
    finally:
        conn.close()

def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], round_to: int = 2) -> str:
    """
    Calculate `numerator / denominator` as a percentage string rounded **up**
    to `round_to` decimal places (ceiling rounding).  This rounding policy
    mimics the presentation style frequently used in financial statements
    where small changes are never rounded down to zero.

    Example
    =======
    >>> calculate_percentage(1, 3)
    '33.34%'
    """
    if denominator == 0:
        raise ZeroDivisionError("denominator must not be zero")

    from math import ceil

    raw = (numerator / denominator) * 100
    factor = 10 ** round_to
    rounded_up = ceil(raw * factor) / factor
    format_str = f"{{:.{round_to}f}}%"
    return format_str.format(rounded_up)
