import sqlite3
from typing import List, Optional

DB_PATH = "synthetic_finance.db"  # Default path; tests will ensure DB is created here.

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to fetch a single float value from the database."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------- Public Tools to be exposed to the agent ---------------- #

def get_statutory_surplus_amount(subsidiary_type: str, year: int) -> float:
    """
    Retrieve the statutory capital & surplus amount (in USD millions) for the
    given subsidiary type and year.

    Parameters
    ----------
    subsidiary_type : str
        The type of subsidiary, e.g. "property_and_casualty", "us_life", etc.
    year : int
        Calendar year (e.g. 2012).

    Returns
    -------
    float
        Statutory surplus amount for the specified subsidiary and year.
    """
    query = """
        SELECT amount_millions
        FROM statutory_surplus
        WHERE subsidiary_type = ? AND year = ?
    """
    result = _fetch_single_value(query, (subsidiary_type, year))
    if result is None:
        raise ValueError(f"No surplus data found for {subsidiary_type} in {year}.")
    return result


def calculate_growth_rate(new_value: float, old_value: float, as_percentage: bool = True) -> float:
    """
    Calculate the growth rate between two numbers.

    Parameters
    ----------
    new_value : float
        The value for the more recent period (numerator of the change).
    old_value : float
        The value for the older period (denominator).
    as_percentage : bool, default True
        If True, returns the result multiplied by 100 (percentage form).

    Returns
    -------
    float
        The growth rate. If `as_percentage` is True this is a percentage number
        (e.g., 3.1 means 3.1%). Otherwise it's a decimal (e.g., 0.031).
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value cannot be zero when calculating growth rate.")
    rate = (new_value - old_value) / old_value
    return rate * 100 if as_percentage else rate


def list_available_years(subsidiary_type: str) -> List[int]:
    """
    Return a sorted list of years for which surplus data exists for the given
    subsidiary type. This can help an agent discover what years are available
    before fetching amounts.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT DISTINCT year
        FROM statutory_surplus
        WHERE subsidiary_type = ?
        ORDER BY year ASC
        """,
        (subsidiary_type,)
    )
    years = [row[0] for row in cur.fetchall()]
    conn.close()
    return years