import sqlite3
from pathlib import Path
from typing import List, Tuple

_DB_PATH = Path(__file__).parent / "synthetic_finance.db"

############################################################
# Low-level helper (not exposed as a tool)                 #
############################################################

def _get_connection():
    """Return a read-only SQLite connection to the synthetic DB."""
    # The URI with immutable=1 opens the database in read-only mode which
    # is preferable for tool safety.
    uri = f"file:{_DB_PATH.as_posix()}?mode=ro&immutable=1"
    return sqlite3.connect(uri, uri=True)

############################################################
# Tools                                                    #
############################################################


def fetch_variance_amount(category: str) -> float:
    """
    Retrieve the variance amount (in millions) for the given revenue
    category.

    Parameters
    ----------
    category : str
        The descriptive name of the variance line item, e.g. "Base Revenue"
        or "Volume/Weather".

    Returns
    -------
    float
        The variance amount in millions of dollars. Raises `ValueError` if
        the category does not exist in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount_millions FROM revenue_variances
            WHERE LOWER(category) = LOWER(?)
            LIMIT 1;
            """,
            (category,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"Category '{category}' not found in database.")
        return float(row[0])


def round_to_nearest_five(percent_value: float) -> int:
    """
    Round a numeric *percent_value* to the nearest multiple of 5 and return
    it as an integer.

    Example
    -------
    >>> round_to_nearest_five(36.3)
    35
    >>> round_to_nearest_five(37.8)
    40
    """
    return int(5 * round(percent_value / 5))
