import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _query_single_value(year: int, segment: str) -> int:
    """Internal helper that pulls the revenue amount (in thousands) for a given
    fiscal year and segment from the SQLite database. Raises ValueError if no
    matching row is found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_thousands
        FROM revenues
        WHERE fiscal_year = ? AND segment = ?
        """,
        (year, segment),
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No data for segment='{segment}' in year={year}.")
    return row[0]


# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_revenue_for_segment(year: int, segment: str) -> int:
    """Return the revenue (in thousands of dollars) for the specified segment and
    fiscal year.

    Example usage:
    >>> get_revenue_for_segment(2006, "merchant services")
    788500
    """
    return _query_single_value(year, segment)


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float], round_to_whole: bool = True) -> str:
    """Calculate what percentage *numerator* represents of *denominator*.

    Args:
        numerator: The part value.
        denominator: The whole value.
        round_to_whole: Whether to round to the nearest whole percent (default
            True).  If False, one decimal place of precision is returned.

    Returns:
        A string like "87%" or "86.7%".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when calculating percentage.")

    pct = (numerator / denominator) * 100
    if round_to_whole:
        pct = round(pct)
        return f"{pct}%"
    else:
        pct_str = f"{pct:.1f}%"  # one decimal place
        return pct_str
