import sqlite3
from functools import lru_cache
from typing import Union

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


@lru_cache(maxsize=1)
def _get_connection():
    """Return a cached connection to the local SQLite database."""
    return sqlite3.connect(_DB_PATH)


def get_other_assets_amount(year: int) -> Union[int, float]:
    """Return Adobe's reported 'other assets' amount (in thousands of USD) for the
    specified fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year for which the amount is requested (e.g., 2008, 2009).

    Returns
    -------
    Union[int, float]
        The amount recorded for 'other assets' in the given fiscal year, stored
        in *thousands* of U.S. dollars. If the year is not found in the database
        this function raises a ``ValueError``.
    """
    conn = _get_connection()
    cur = conn.cursor()
    cur.execute("SELECT amount_thousands FROM other_assets WHERE fiscal_year = ?", (year,))
    row = cur.fetchone()
    if row is None:
        raise ValueError(f"No data for fiscal year {year} in 'other_assets' table.")
    return row[0]


def calculate_difference(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute the absolute change between two numeric values.

    This helper function purposefully does *not* compute the percentage – it only
    produces the numerator of a growth-rate calculation so that an agent must
    take an additional step to convert the difference into a percentage change.
    """
    return new_value - old_value


def calculate_percentage_change(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Return the percentage change from ``old_value`` to ``new_value``.

    A positive result means growth; a negative result means shrinkage.
    The returned number is *not* rounded – callers may format it as they wish.
    """
    if old_value == 0:
        raise ZeroDivisionError("The old value is zero; percentage change is undefined.")
    return (new_value - old_value) / old_value * 100.0