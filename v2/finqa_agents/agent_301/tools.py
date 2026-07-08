import sqlite3
from typing import Dict, List, Tuple

DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py

###############################################################
# Helper-level abstractions built on top of the SQLite database
# Each function below constitutes a TOOL that an agent can call
# to gradually arrive at the final answer.
###############################################################

def list_available_loan_report_years() -> List[int]:
    """
    Return a sorted list of all calendar years for which the firm has
    a recorded value in the wholesale_loans_reported table.
    Example usage:
        >>> list_available_loan_report_years()
        [2012, 2013]
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM wholesale_loans_reported ORDER BY year ASC;")
        rows = cur.fetchall()
    return [year for (year,) in rows]


def get_loans_reported_amount(year: int) -> float:
    """
    Fetch the amount (in millions) of loans reported for the specified year.
    The value corresponds to the figure presented in the bank's
    "loans 2013 reported" line of the wholesale credit table.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2012, 2013).

    Returns
    -------
    float
        Dollar amount in MILLIONS.  If the year is not present, raises
        a ValueError so that the agent learns to query list_available_loan_report_years()
        first.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_millions FROM wholesale_loans_reported WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No loans reported figure found for year {year}.")
    return row[0]


def calculate_percentage_change(old_value: float, new_value: float, rounding: str = "nearest") -> str:
    """
    Compute the percentage change from old_value to new_value.

    Parameters
    ----------
    old_value : float
        The baseline numeric value (e.g., 2012 loans).
    new_value : float
        The comparison numeric value (e.g., 2013 loans).
    rounding : str, optional
        Either "nearest" (default) or "exact".  When "nearest", the result is
        rounded to the nearest whole percent and returned as a string with a
        percent symbol (e.g., "3%").  When "exact", the precise float value is
        returned WITHOUT a percent sign.

    Returns
    -------
    str
        Percentage change formatted according to the rounding argument.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing a percentage change.")
    change = (new_value - old_value) / old_value * 100.0
    if rounding == "nearest":
        return f"{round(change)}%"
    else:
        return f"{change}%"