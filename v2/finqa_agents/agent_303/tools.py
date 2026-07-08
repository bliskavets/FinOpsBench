import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # Default location created by synthetic_db_generator.py


def _get_connection(db_path: Optional[str] = None):
    """Return a sqlite3 connection to the synthetic finance database.

    Parameters
    ----------
    db_path : str, optional
        Override path to the sqlite database. By default the function
        will attempt to connect to ``synthetic_finance.db`` located in
        the current working directory.
    """
    return sqlite3.connect(db_path or _DB_PATH)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def fetch_collateral_amount(year: int, db_path: Optional[str] = None) -> float:
    """Return the collateral amount (in billions of USD) for a given year.

    The function queries the *collateral_amounts* table that stores one
    row per fiscal year with the aggregate fair value of collateral
    held as agent.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2008, 2009).
    db_path : str, optional
        Path to the sqlite database if it is not in the default
        location.

    Returns
    -------
    float
        Collateral amount for the requested year **in billions of USD**.
    """
    conn = _get_connection(db_path)
    try:
        cur = conn.execute(
            "SELECT amount_billion FROM collateral_amounts WHERE year = ?", (year,)
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No collateral information found for year {year}.")
        return float(row[0])
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def calculate_percent_change(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    The returned value follows the standard definition::

        percent_change = (new_value - old_value) / old_value * 100

    Parameters
    ----------
    new_value : float
        The reference "after" value.
    old_value : float
        The reference "before" value.

    Returns
    -------
    float
        Percentage change rounded to one decimal place.
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value cannot be zero when computing percent change.")
    return round((new_value - old_value) / old_value * 100, 1)
