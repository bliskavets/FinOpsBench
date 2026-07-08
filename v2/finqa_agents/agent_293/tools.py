import sqlite3
from typing import List, Union
from pathlib import Path

DB_PATH = Path(__file__).parent / "synthetic_finance.db"

# ---------------------------------------------------------------------------
# Helper to create a read-only connection to the SQLite database
# ---------------------------------------------------------------------------

def _get_connection():
    """Return a *new* SQLite connection to the synthetic finance DB.

    The connection is opened in read-only mode to prevent accidental writes by
    agents using the tools.
    """
    uri = f"file:{DB_PATH.resolve()}?mode=ro"
    return sqlite3.connect(uri, uri=True)

# ---------------------------------------------------------------------------
# Tool definitions
# ---------------------------------------------------------------------------

def list_years_with_intangible_assets() -> List[int]:
    """
    Return a list of years for which the database contains a recorded TOTAL
    amount of intangible assets (expressed in thousands of the reporting
    currency).

    Example usage:
        >>> list_years_with_intangible_assets()
        [2011, 2012]
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT year FROM intangible_assets ORDER BY year ASC;")
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_intangible_assets_amount(year: int) -> Union[int, None]:
    """
    Given a calendar *year*, return the reported TOTAL amount of intangible
    assets (in thousands).  If the year does not exist in the database the
    function returns ``None``.

    Example usage:
        >>> get_intangible_assets_amount(2012)
        204866
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT amount_thousands FROM intangible_assets WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def calculate_average(values: List[Union[int, float]]) -> float:
    """
    Compute and return the arithmetic mean of the provided *values* list.

    The caller is responsible for ensuring the list is not empty.  The result
    is returned as a floating-point number and no rounding is applied.

    Example usage:
        >>> calculate_average([204866, 218883])
        211874.5
    """
    if not values:
        raise ValueError("Input list for calculate_average must not be empty.")
    return sum(values) / len(values)
