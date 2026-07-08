import sqlite3
from pathlib import Path
from typing import Union

# Path to the database that synthetic_db_generator.py creates.
DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

############################
#       DB HELPERS         #
############################

def _fetch_single_value(query: str, params: tuple) -> Union[float, int]:
    """Internal helper that executes a scalar SQL query and returns the first column
    of the first row. This helper is *not* exposed to the agent – it exists purely
    to keep the public tool interface clean and abstracted from SQL details.
    """
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file not found at {DB_PATH}. Did you run synthetic_db_generator.py first?"
        )
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        if row is None:
            raise ValueError("No matching data found for the given parameters.")
        return row[0]

############################
#          TOOLS           #
############################

def get_avg_daily_var_interest_rates(year: int) -> float:
    """Return the Average Daily VaR (in USD millions) for the *interest rates*
    risk category for a specific **year**.

    Parameters
    ----------
    year : int
        The fiscal year of interest (e.g., 2016, 2017).

    Returns
    -------
    float
        Average Daily VaR expressed in millions of USD for the requested year.
    """
    query = """
        SELECT avg_daily_var_mln
        FROM market_var
        WHERE year = ? AND LOWER(category) = 'interest rates'
    """
    return _fetch_single_value(query, (year,))

def compute_percentage_change(old_value: float, new_value: float) -> str:
    """Compute the percentage change from **old_value** to **new_value**.

    The formula used is::

        (new - old) / old * 100

    The result is rounded to the nearest whole number and returned as a string
    with a trailing percent sign, e.g. "-11%".
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percentage change.")
    pct = (new_value - old_value) / old_value * 100.0
    # Round to nearest integer using Python's built-in round (bankers rounding)
    pct_rounded = int(round(pct))
    # Format with a percent sign and preserve the sign (e.g., -11%)
    return f"{pct_rounded}%"