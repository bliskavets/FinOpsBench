import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path("synthetic_finance.db")  # The generator always stores the DB with this name in the cwd

#######################################################################
#                           BASIC  TOOLS                             #
#######################################################################

def _run_simple_query(date: str, category: str) -> Optional[float]:
    """Internal helper – returns the amount_billion for the given date/category or None if not found."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Run synthetic_db_generator.py first."
        )
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_billion
        FROM commercial_paper_outstanding
        WHERE report_date = ? AND entity_category = ?
        """,
        (date, category),
    )
    row = cur.fetchone()
    conn.close()
    return float(row[0]) if row else None


def get_commercial_paper_amount(date: str, entity_category: str) -> float:
    """
    Return the outstanding commercial paper amount (in billions of dollars) for the given
    reporting date and entity category.

    Parameters
    ----------
    date : str
        Reporting date in the format YYYY-MM-DD (e.g. "2010-12-31").
    entity_category : str
        One of the categories stored in the DB (e.g. "bank", "non-bank", "total_citigroup").

    Example usage (agent):
        >>> amount_bank = get_commercial_paper_amount("2010-12-31", "bank")
    """
    result = _run_simple_query(date, entity_category)
    if result is None:
        raise ValueError(
            f"No commercial paper data found for date={date} and category='{entity_category}'."
        )
    return result


def calculate_percentage(part: float, whole: float, rounded: bool = True) -> str:
    """
    Generic utility that calculates what percentage `part` is of `whole`.

    Parameters
    ----------
    part : float
        The numerator.
    whole : float
        The denominator (must be non-zero).
    rounded : bool, default=True
        If True, rounds to the nearest whole percent and returns a string with a '%' sign.
        If False, returns raw float.

    Returns
    -------
    str or float
        If rounded=True (default) returns like "61%". Otherwise returns e.g. 60.59.
    """
    if whole == 0:
        raise ValueError("'whole' value for percentage computation must be non-zero.")
    pct = (part / whole) * 100
    return f"{round(pct)}%" if rounded else pct
