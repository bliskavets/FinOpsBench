import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # Default path used by the DB generator

# ---------------------------------------------------------------------------
#                               CORE TOOLS
# ---------------------------------------------------------------------------

def get_total_operating_revenue(year: int) -> int:
    """Return Union Pacific's total operating revenue (in millions of USD) for the
    requested calendar year.

    Parameters
    ----------
    year : int
        Four-digit calendar year. Must exist in the database.

    Returns
    -------
    int
        Total operating revenue for the given year, expressed in millions of
        U.S. dollars.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.execute(
            "SELECT total_revenue_mil FROM operating_revenues WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Revenue for year {year} not found in the database.")
        return row[0]
    finally:
        conn.close()


def calculate_percentage(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """Return the percentage ratio of *numerator* to *denominator*.

    The function does **not** do any rounding; it returns the raw percentage
    (e.g. 104.95).  Helper functions can be used for formatting/rounding.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator must be non-zero when calculating a percentage.")
    return (numerator / denominator) * 100.0


def format_percentage_to_whole_string(value: float) -> str:
    """Round a percentage to the nearest whole number and append the percent sign.

    Example: 104.95 -> "105%".
    """
    return f"{round(value)}%"