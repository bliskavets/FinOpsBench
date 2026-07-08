import sqlite3
from pathlib import Path
from typing import Union

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

def _ensure_db_exists():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "The synthetic_finance.db database was not found. Run synthetic_db_generator.py first."
        )


def fetch_accumulated_oci_value(fiscal_year: int) -> float:
    """
    Retrieve the accumulated other comprehensive earnings (loss) value for a given fiscal year.

    Parameters
    ----------
    fiscal_year : int
        The fiscal year for which the value is requested. Example: 2005

    Returns
    -------
    float
        The accumulated other comprehensive earnings (loss) figure for the specified year.
    """
    _ensure_db_exists()
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT value FROM comprehensive_earnings
            WHERE fiscal_year = ?
            """,
            (fiscal_year,),
        )
        row = cur.fetchone()
    if row is None:
        raise ValueError(f"No accumulated OCI value found for fiscal year {fiscal_year}.")
    return float(row[0])


def compute_difference(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """
    Compute the absolute change between two numeric values.

    Useful as a separate step before computing a percentage change so that the
    agent needs more than one tool call to arrive at the solution.
    """
    return new_value - old_value


def compute_percentage_change(old_value: Union[int, float], new_value: Union[int, float]) -> str:
    """
    Calculate the percentage change from an old value to a new value and format it as a whole number percentage string.

    The percentage is
        ((new - old) / |old|) * 100
    rounded to the nearest whole number and suffixed with the percent sign.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change when old_value is zero.")
    percentage = ((new_value - old_value) / abs(old_value)) * 100.0
    rounded = round(percentage)
    return f"{rounded}%"