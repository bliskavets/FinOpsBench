import sqlite3
from functools import lru_cache
from typing import List

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


###############################################################################
# Internal helpers – not exposed to the agent directly
###############################################################################

@lru_cache(maxsize=None)
def _get_connection():
    """Return a cached sqlite connection to the synthetic finance DB."""
    return sqlite3.connect(DB_PATH)


def _query_single_value(sql: str, params: tuple):
    cur = _get_connection().cursor()
    cur.execute(sql, params)
    row = cur.fetchone()
    if row is None:
        raise ValueError("Requested data not found in database.")
    return float(row[0])

###############################################################################
# Public tools – THESE ARE THE FUNCTIONS VISIBLE TO THE AGENT
###############################################################################

def get_available_other_earnings_categories(year: int) -> List[str]:
    """
    Return a list of all earnings categories that are recorded in the synthetic
    finance database for the specified fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2010) for which to list categories.

    Returns
    -------
    List[str]
        A list of category names available for that year. Example output:
        ['interest_income', 'royalty_income', 'share_of_net_earnings', ...]
    """
    cur = _get_connection().cursor()
    cur.execute(
        """
        SELECT DISTINCT category
        FROM other_earnings
        WHERE fiscal_year = ?
        ORDER BY category
        """,
        (year,),
    )
    rows = cur.fetchall()
    return [r[0] for r in rows]


def get_other_earnings_amount(category: str, year: int) -> float:
    """
    Fetch the amount (in millions of USD) for a given category and fiscal year
    from the synthetic finance database.

    Parameters
    ----------
    category : str
        The earnings category name (e.g., 'interest_income', 'total').
    year : int
        The fiscal year of interest.

    Returns
    -------
    float
        The amount in millions of USD for that category and year. If the
        category is not found for the given year, the tool raises an error.
    """
    return _query_single_value(
        """
        SELECT amount_millions
        FROM other_earnings
        WHERE category = ? AND fiscal_year = ?
        """,
        (category, year),
    )


def calculate_percentage(numerator: float, denominator: float, decimals: int = 1) -> str:
    """
    Utility tool to calculate a percentage value (numerator / denominator * 100)
    and format it as a string with a trailing percent sign.

    This abstraction keeps arithmetic separate from data-fetching logic so that
    an agent must combine multiple tools to obtain the final answer.

    Parameters
    ----------
    numerator : float
        The value representing the part.
    denominator : float
        The value representing the whole.
    decimals : int, optional
        How many digits to keep after the decimal point (default is 1).

    Returns
    -------
    str
        A string like '15.9%'.
    """
    if denominator == 0:
        raise ValueError("Denominator is zero; cannot compute percentage.")
    pct = round(numerator / denominator * 100, decimals)
    # Format with fixed number of decimals supplied
    fmt_str = f"{{:.{decimals}f}}%"
    return fmt_str.format(pct)
