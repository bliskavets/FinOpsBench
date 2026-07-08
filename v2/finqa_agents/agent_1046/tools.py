import sqlite3
from typing import Optional

DEFAULT_DB_PATH = "synthetic_finance.db"

# -----------------------------------------------------------------------------
# Tools file (minimal version)
# -----------------------------------------------------------------------------
# This file exposes a handful of **tool functions** that an autonomous agent can
# invoke when solving the task.  Each function contains an easy-to-understand
# docstring so that the agent can figure out what the tool does and when it is
# useful.
# -----------------------------------------------------------------------------
# NOTE:  In this **minimal** toolset we expose ONLY the functionality that is
# needed to obtain the final answer in more than one step:
#   1) fetch the weighted-average grant-date fair value for a particular year;
#   2) compute the percentage increase from one value to another.
# The augmented toolset (created in a later step) will add more distracting yet
# realistic helpers.
# -----------------------------------------------------------------------------


def get_restricted_stock_fair_value(year: int, db_path: str = DEFAULT_DB_PATH) -> Optional[float]:
    """Return the weighted-average grant-date fair value (float) of Humana's
    restricted stock awards for the specified *year*.

    Arguments
    ---------
    year : int
        Calendar year (e.g. 2006, 2007).
    db_path : str, optional
        Path to the SQLite database that holds the synthetic finance data.

    Returns
    -------
    float | None
        The weighted-average grant-date fair value for the requested year, or
        ``None`` if the year is not present in the database.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT weighted_avg_grant_date_fair_value
          FROM restricted_stock_fair_value
         WHERE year = ?
        """,
        (year,),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return float(row[0])


def calculate_percentage_increase(old_value: float, new_value: float) -> float:
    """Calculate the percentage increase from *old_value* to *new_value*.

    Formula:  (new − old) / old × 100

    Both inputs must be positive real numbers.  The function returns a float
    representing the percentage change (for example 12.5 for a 12.5 % increase,
    –8.0 for an 8 % decrease, etc.).
    """
    if old_value == 0:
        raise ValueError("old_value must be non-zero to compute percentage change.")
    return (new_value - old_value) / old_value * 100


# A small utility that some agents may find handy (not strictly necessary but
# helps them steer formatting themselves):

def format_percentage(value: float, decimals: int = 2) -> str:
    """Return *value* formatted as a percentage string with the requested number
    of decimal places, followed by a percent sign.  E.g., 16.974 → "16.97%"."""
    fmt = f"{{:.{decimals}f}}%"
    return fmt.format(value)


__all__ = [
    "get_restricted_stock_fair_value",
    "calculate_percentage_increase",
    "format_percentage",
]