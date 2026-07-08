import sqlite3
from pathlib import Path
from typing import Tuple

_DB_PATH = Path(__file__).resolve().parent / "synthetic_finance.db"

######################################################################
# Tool 1
######################################################################

def get_htm_security_cost_and_fair_value(as_of_date: str) -> Tuple[float, float]:
    """
    Retrieve the held-to-maturity (HTM) securities balances at cost and at fair
    value for a given reporting date.

    Parameters
    ----------
    as_of_date : str
        The reporting date in ISO format (YYYY-MM-DD).

    Returns
    -------
    Tuple[float, float]
        A tuple containing (cost_in_millions, fair_value_in_millions).
    """
    with sqlite3.connect(_DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT cost_millions, fair_millions
            FROM held_to_maturity_securities
            WHERE as_of_date = ?
            """,
            (as_of_date,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(
                f"No held-to-maturity securities found for date {as_of_date}."
            )
        return float(row[0]), float(row[1])

######################################################################
# Tool 2
######################################################################

def percentage_change(original_value: float, new_value: float) -> float:
    """
    Compute percentage change from an original value to a new value.

    Formula used:
        (new_value − original_value) / original_value × 100

    Returned value is rounded to one decimal place to match typical
    financial-reporting precision.
    """
    if original_value == 0:
        raise ZeroDivisionError("Original value cannot be zero when computing percentage change.")
    change = (new_value - original_value) / original_value * 100.0
    return round(change, 1)
