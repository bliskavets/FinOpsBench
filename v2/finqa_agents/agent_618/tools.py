import sqlite3
from functools import wraps
from typing import Union

# Default location of the generated SQLite database. The synthetic_db_generator.py
# as well as its augmented version will store the DB in the same place, so the
# tools can rely on this constant.
DB_PATH = "synthetic_finance.db"


def _with_connection(func):
    """Decorator that injects a SQLite connection (read-only) into the wrapped
    function and ensures it is closed afterwards. The decorated function must
    accept a kwarg named ``conn``.
    """

    @wraps(func)
    def wrapper(*args, **kwargs):
        conn = sqlite3.connect(DB_PATH)
        try:
            kwargs["conn"] = conn
            return func(*args, **kwargs)
        finally:
            conn.close()

    return wrapper


# --------------------------------------------------------------------------- #
#                             DOMAIN-LEVEL TOOLS                              #
# --------------------------------------------------------------------------- #

@_with_connection
def get_incremental_severance_expense(year: int, *, conn=None) -> float:
    """Return the incremental severance expense for the given year.

    Parameters
    ----------
    year : int
        Fiscal year of interest.

    Returns
    -------
    float
        Incremental severance expense (can be negative if indicated by
        parentheses in the original disclosure).
    """
    cur = conn.execute(
        """SELECT incremental FROM severance_expenses WHERE year = ?""", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No incremental severance expense found for year {year}.")
    return float(row[0])


@_with_connection
def get_total_severance_expense(year: int, *, conn=None) -> float:
    """Return the total severance expense for the given year.

    The value corresponds to the line item "total severance expenses" disclosed
    in the scenario description.
    """
    cur = conn.execute(
        """SELECT total FROM severance_expenses WHERE year = ?""", (year,)
    )
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No total severance expense found for year {year}.")
    return float(row[0])


def calculate_percentage(part: Union[int, float], whole: Union[int, float], decimals: int = 1) -> str:
    """Return the percentage representation of *part* over *whole*.

    A typical usage pattern is to first obtain *part* and *whole* via other
    domain tools and then translate them into a human-readable percentage.

    Parameters
    ----------
    part : float | int
        Numerator of the ratio.
    whole : float | int
        Denominator of the ratio.
    decimals : int, default 1
        Number of decimal places to keep.

    Returns
    -------
    str
        Formatted percentage, e.g. "2.6%".
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' must be non-zero when computing a percentage.")
    pct = part / whole * 100
    format_str = f"{{pct:.{decimals}f}}%"
    return format_str.format(pct=pct)
