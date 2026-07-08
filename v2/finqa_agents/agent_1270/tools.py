import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_one(query: str, params: Tuple) -> float:
    """Internal helper to run a SELECT that is expected to return a single row / single column."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Query returned no result for params %s" % (params,))
    return row[0]


# ------------------------- PUBLIC TOOLS -------------------------

def get_decommissioning_fair_value_difference(company_name: str, year: int) -> float:
    """
    Return the numeric difference (in millions of dollars) between the fair value of the
    securities held in the decommissioning trust funds and the amounts deposited plus the
    earnings on those deposits for a given company and year.

    Parameters
    ----------
    company_name : str
        The full legal name of the operating company (case-insensitive).
    year : int
        The calendar year of interest (e.g. 2001, 2002).

    Returns
    -------
    float
        The signed dollar amount (millions). A negative number represents an unrealised loss
        while a positive number represents an unrealised gain.
    """
    query = """
        SELECT diff_amount
        FROM company_fair_value_diff
        WHERE lower(company_name) = lower(?) AND year = ?
    """
    return _fetch_one(query, (company_name, year))


def compute_percent_change(previous_value: float, current_value: float) -> float:
    """
    Compute the percentage change from the previous value (e.g. 2001 amount) to the current
    value (e.g. 2002 amount).

    The formula used is:
        (previous_value - current_value) / abs(current_value) * 100

    This mirrors how analysts often express the shrinkage or growth relative to the most
    recent period while preserving the sign information.

    Parameters
    ----------
    previous_value : float
        The earlier period figure.
    current_value : float
        The later period figure (denominator).

    Returns
    -------
    float
        The percentage change. For example, an output of 1221.0 represents 1221%.
    """
    if current_value == 0:
        raise ZeroDivisionError("current_value cannot be zero when computing percent change.")
    return (previous_value - current_value) / abs(current_value) * 100


def format_as_percent(value: float, rounding: int = 0) -> str:
    """
    Convert a numeric percentage into a human-readable string with a percent sign.

    Parameters
    ----------
    value : float
        The percentage number (e.g. 1221.3).
    rounding : int, optional
        Number of decimal places to round to, default is 0 which yields whole-number percent.

    Returns
    -------
    str
        Formatted percentage (e.g. "1221%" or "1221.3%").
    """
    if rounding is None:
        return f"{value}%"
    else:
        fmt = f"{{:.{rounding}f}}%" if rounding > 0 else "{:.0f}%"
        return fmt.format(round(value, rounding))
