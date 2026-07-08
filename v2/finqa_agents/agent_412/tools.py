import os
import sqlite3
from typing import Union

# Default path the environment will use for the synthetic database
DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")

###############################################################################
# Tool 1: fetch the amount of floating-rate notes for a given fiscal year      #
###############################################################################

def get_floating_rate_note_amount(year: Union[int, str]) -> float:
    """
    Retrieve the notional amount (in millions of USD) of floating-rate notes
    that mature (or are otherwise due) in the specified fiscal **year**.

    Parameters
    ----------
    year : int | str
        Four–digit calendar year (e.g., 2016, 2017).

    Returns
    -------
    float
        The amount, expressed in millions of USD, associated with floating-rate
        notes due in the provided year.

    Usage example
    -------------
    >>> get_floating_rate_note_amount(2016)
    126.0
    """
    # Ensure integer year for the SQL query
    try:
        year_int = int(year)
    except ValueError:
        raise ValueError("Year must be convertible to an integer (YYYY format).")

    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Synthetic finance database not found at '{DB_PATH}'. Have you run the generator?"
        )

    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_million FROM floating_rate_notes WHERE fiscal_year = ?;",
            (year_int,),
        )
        row = cur.fetchone()

    if row is None:
        raise ValueError(f"No floating-rate note data available for year {year_int}.")

    return float(row[0])

###############################################################################
# Tool 2: compute the ratio between two numeric amounts                       #
###############################################################################

def compute_ratio(numerator: Union[int, float], denominator: Union[int, float]) -> float:
    """
    Compute the **ratio** of *numerator* to *denominator* and round the result
    to two decimal places using standard rounding rules.

    This helper is purposely separated from data-retrieval functions so an agent
    must perform at least two reasoning/tool-invocation hops:
      1. Fetch the first amount.
      2. Fetch the second amount.
      3. Invoke this tool to calculate the final answer.

    Parameters
    ----------
    numerator : int | float
        The value that will appear on the top of the ratio fraction.
    denominator : int | float
        The value that will appear on the bottom of the ratio fraction. Must be
        non-zero.

    Returns
    -------
    float
        The ratio rounded to two decimal places.
    """
    try:
        numerator_val = float(numerator)
        denominator_val = float(denominator)
    except (TypeError, ValueError):
        raise ValueError("Both numerator and denominator must be numeric.")

    if denominator_val == 0:
        raise ZeroDivisionError("Denominator may not be zero when computing a ratio.")

    ratio = numerator_val / denominator_val
    # Round to two decimal places following financial-style presentation.
    return round(ratio, 2)

__all__ = [
    "get_floating_rate_note_amount",
    "compute_ratio",
]