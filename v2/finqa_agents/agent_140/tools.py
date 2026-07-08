import sqlite3
from pathlib import Path
from typing import Optional

# Default path where the synthetic database will be created by
# synthetic_db_generator.py.  The agent and evaluation scripts can
# override this by setting DB_PATH before importing the tools or by
# calling `set_db_path`.
DB_PATH = Path("synthetic_finance.db")


def set_db_path(path: str | Path):
    """Allow external code to change the location of the SQLite file."""
    global DB_PATH
    DB_PATH = Path(path)


# ---------------------------------------------------------------------------
# Internal helper
# ---------------------------------------------------------------------------

def _get_connection() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database file '{DB_PATH}' was not found. Make sure the synthetic "
            "database generator has been executed before using the tools."
        )
    # We keep `check_same_thread=False` so the same connection can be reused
    # by an async agent implementation, if any.
    return sqlite3.connect(DB_PATH, check_same_thread=False)


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

def get_expected_benefit_payment(year: int) -> Optional[float]:
    """
    Retrieve the expected benefit payment (in millions of USD) for the given
    calendar year.

    Parameters
    ----------
    year : int
        The calendar year for which the expected benefit payment is requested.

    Returns
    -------
    float | None
        The amount (in millions) if the year exists in the database; otherwise
        ``None``.
    """
    query = "SELECT amount_millions FROM benefit_payments WHERE year = ?;"
    with _get_connection() as conn:
        cur = conn.execute(query, (year,))
        row = cur.fetchone()
        return None if row is None else float(row[0])


def calculate_percent_change(start_value: float, end_value: float) -> float:
    """
    Calculate the absolute percent change from *start_value* to *end_value*.

    The formula used is: ``abs((end_value - start_value) / start_value * 100)``.

    Parameters
    ----------
    start_value : float
        The baseline value.
    end_value : float
        The value to compare against the baseline.

    Returns
    -------
    float
        The absolute percent change, expressed as a percentage (e.g. 11.11 for
        an 11.11% change).

    Raises
    ------
    ValueError
        If *start_value* is zero, as the percent change would be undefined.
    """
    if start_value == 0:
        raise ValueError("start_value cannot be zero when computing percent change")
    return abs((end_value - start_value) / start_value * 100)


__all__ = [
    "set_db_path",
    "get_expected_benefit_payment",
    "calculate_percent_change",
]