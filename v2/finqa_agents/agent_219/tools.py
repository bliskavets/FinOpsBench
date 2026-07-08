import sqlite3
import os
import math

# Default path to the synthetic database that is created by synthetic_db_generator.py
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _get_connection():
    """Internal helper: returns a sqlite3 connection to the synthetic DB."""
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Make sure to run the "
            "database generator first."
        )
    return sqlite3.connect(DB_PATH)


# ----------------------- Public Tools ----------------------- #

def get_maturity_amount(year: str) -> int:
    """
    Retrieve the scheduled debt maturity amount (in thousands of USD) for a given year.

    Parameters
    ----------
    year : str
        The year for which the maturity amount is requested. For example: "2009", "2010".

    Returns
    -------
    int
        The maturity amount corresponding to the provided year.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT amount FROM maturities WHERE year = ?", (year,))
    row = cur.fetchone()
    conn.close()

    if row is None:
        raise ValueError(f"No maturity information found for year '{year}'.")
    return row[0]


def compute_percentage_growth(previous_value: int, current_value: int) -> str:
    """
    Compute the percentage growth (or decline) between two numeric values using the
    formula required for the question.

    The percentage change is calculated as:
        (current_value - previous_value) / current_value * 100

    The result is truncated (not rounded) to one decimal place and returned as a
    string with a percent sign.

    Parameters
    ----------
    previous_value : int
        The earlier value (e.g., the amount for 2009).
    current_value : int
        The later value (e.g., the amount for 2010).

    Returns
    -------
    str
        The percentage change formatted as a string with one decimal place and a "%" sign.
    """
    if current_value == 0:
        raise ZeroDivisionError("Current value must not be zero when computing growth.")

    raw_pct = (current_value - previous_value) / current_value * 100.0
    # Truncate toward zero to one decimal place
    truncated = math.trunc(raw_pct * 10) / 10.0
    return f"{truncated}%"