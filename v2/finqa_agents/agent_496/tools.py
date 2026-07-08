import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py

###############################
# Low-level helper (internal) #
###############################

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes `query` against the local SQLite DB and returns
    the first column of the first row, or ``None`` if nothing found.
    The helper is *not* exposed to the agent – the public tools wrap it.
    """
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

####################
# Public tool APIs #
####################

def get_absolute_valuation_movement(year: int, movement_type: str) -> float:
    """Return the *absolute* amount (always positive) recorded for a particular
    valuation movement type in a given fiscal year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2016, 2017, 2018).
    movement_type : str
        Category of movement, for example "reductions" or "increases".

    Returns
    -------
    float
        The absolute numeric value for the requested movement.  Raises
        ``ValueError`` if no data is available.
    """
    value = _fetch_single_value(
        """SELECT absolute_amount FROM valuation_movements
               WHERE year = ? AND movement_type = ?""",
        (year, movement_type.lower()),
    )
    if value is None:
        raise ValueError(f"No absolute amount found for '{movement_type}' in {year}.")
    return float(value)


def calculate_percentage_increase(original: float, new: float) -> float:
    """Compute the percentage increase from `original` to `new`.

    The computation is:
        (new − original) / original × 100

    A negative result indicates a decrease.  Zero division raises
    ``ZeroDivisionError``.

    Parameters
    ----------
    original : float
        Starting (base) value.
    new : float
        Ending (comparison) value.

    Returns
    -------
    float
        Percentage change expressed as a Python ``float`` (e.g. 12.5 for 12.5%).
    """
    if original == 0:
        raise ZeroDivisionError("Original value is zero; cannot compute percentage change.")
    return (new - original) / original * 100.0
