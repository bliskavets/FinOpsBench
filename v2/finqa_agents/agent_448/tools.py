import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"


def fetch_noncontrolling_net_income(year: int, db_path: str = DB_PATH) -> float:
    """
    Retrieve the net income attributable to non-controlling interests (in millions) for the specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year to query, e.g. 2008.
    db_path : str, optional
        Path to the SQLite database.  Defaults to the generated synthetic_finance.db.

    Returns
    -------
    float
        The amount (in millions of USD) recorded for that year.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT net_income_million FROM noncontrolling_income WHERE year = ?;",
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(f"No data available for year {year} in the database.")
    return float(row[0])


def compute_difference(new_value: float, old_value: float) -> float:
    """
    Compute the absolute change between two numeric values.

    This helper exists as a separate tool so that an agent must perform more than
    one hop to reach the final answer.

    Returns the raw difference (new_value - old_value).
    """
    return new_value - old_value


def compute_percentage_increase(difference: float, base_value: float) -> float:
    """
    Convert an absolute difference into a percentage change relative to the base value.

    Parameters
    ----------
    difference : float
        The numerator (e.g., new - old).
    base_value : float
        The denominator (original value).

    Returns
    -------
    float
        Percentage change expressed as a numeric value (e.g., 5.0 means 5%).
    """
    if base_value == 0:
        raise ZeroDivisionError("Base value cannot be zero when computing percentage change.")
    return difference / base_value * 100
