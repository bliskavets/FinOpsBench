import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper to fetch a single (numeric) cell from the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


def get_yearly_dividend_per_share(company_symbol: str, year: int) -> float:
    """
   Return the total dividends paid per share for the given company and year.

    Parameters
    ----------
    company_symbol : str
        The ticker of the company (e.g., "LMT").
    year : int
        The fiscal year of interest (e.g., 2018).

    Returns
    -------
    float
        Total dividends paid per share for that year (the value stored under period == 'YEAR').
    """
    query = (
        "SELECT dividend_per_share FROM dividends "
        "WHERE company_symbol = ? AND year = ? AND period = 'YEAR'"
    )
    result = _fetch_single_value(query, (company_symbol, year))
    if result is None:
        raise ValueError(f"No yearly dividend info found for {company_symbol} {year}")
    return float(result)


def calculate_percentage_change(new_value: float, old_value: float, decimals: int = 1) -> float:
    """
   Calculate the percentage change from old_value to new_value.

    This abstraction lets an agent off-load arithmetic to the tool layer rather
    than performing it manually.

    Parameters
    ----------
    new_value : float
        The newer figure (e.g., 2018 dividend).
    old_value : float
        The older baseline figure (e.g., 2017 dividend).
    decimals : int, default 1
        Number of decimal places to round to – mirrors common financial
        reporting practice.

    Returns
    -------
    float
        Percentage change rounded to the specified precision (e.g., 9.9).
    """
    if old_value == 0:
        raise ZeroDivisionError("Old value is zero; cannot compute percentage change.")
    change = (new_value - old_value) / old_value * 100
    return round(change, decimals)


def format_as_percentage(value: float, trailing_percent_sign: bool = True) -> str:
    """
   Format a numeric value as a percentage string.

    Parameters
    ----------
    value : float
        The numeric percentage (e.g., 9.9).
    trailing_percent_sign : bool, default True
        Whether to append the '%' sign.

    Returns
    -------
    str
        Formatted percentage string (e.g., '9.9%' or '9.9').
    """
    return f"{value}%" if trailing_percent_sign else f"{value}"
