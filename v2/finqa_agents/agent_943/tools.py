import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

# -----------------------------------------------------------------------------
# Tool 1: Fetch a single year's wholesale lending-related commitment
# -----------------------------------------------------------------------------

def get_wholesale_commitment(year: int, db_path: str = DB_PATH) -> Union[float, None]:
    """
    Retrieve the amount (in billions of USD) of JPMorgan Chase's wholesale
    lending-related commitments for a given year.

    Parameters
    ----------
    year : int
        Calendar year to query (e.g., 2010).
    db_path : str, optional
        File path of the SQLite database.  Defaults to the canonical
        `synthetic_finance.db` produced by `synthetic_db_generator.py`.

    Returns
    -------
    float | None
        Commitment amount in billions if the year exists in the database;
        otherwise, None.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT amount_billion FROM wholesale_commitments WHERE year = ?", (year,)
    )
    row = cur.fetchone()
    conn.close()

    if row is None:
        return None
    return float(row[0])


# -----------------------------------------------------------------------------
# Tool 2: Compute the ratio between two numerical values
# -----------------------------------------------------------------------------

def compute_ratio(numerator: float, denominator: float, precision: int = 2) -> str:
    """
    Compute the ratio `numerator / denominator` and return it as a string
    truncated (not rounded) to a fixed number of decimal places.

    Parameters
    ----------
    numerator : float
        The value in the numerator (e.g., 2010 commitment amount).
    denominator : float
        The value in the denominator (e.g., 2009 commitment amount).
    precision : int, default 2
        Number of decimal places to retain (truncation, *not* rounding).

    Returns
    -------
    str
        Ratio formatted as a string with up to `precision` decimal places. Any
        superfluous trailing zeros and decimal points are removed so that, for
        example, 0.90 becomes "0.9" and 1.00 becomes "1".
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator cannot be zero when computing a ratio.")

    ratio = numerator / denominator
    # Truncate (not round) to the desired precision.
    factor = 10 ** precision
    truncated_value = int(ratio * factor) / factor
    # Format while stripping trailing zeros and the decimal point if not needed.
    formatted = f"{truncated_value:.{precision}f}".rstrip("0").rstrip(".")
    return formatted
