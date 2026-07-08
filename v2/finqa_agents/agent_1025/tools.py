import os
import sqlite3
from typing import Union

_DB_PATH = os.getenv("SYNTHETIC_FINANCE_DB", "synthetic_finance.db")


def _fetch_single_value(query: str, params: tuple) -> Union[float, int]:
    """Internal helper to execute a SELECT that returns a single scalar value."""
    if not os.path.exists(_DB_PATH):
        raise FileNotFoundError(
            f"Database file '{_DB_PATH}' was not found. Did you run synthetic_db_generator.py?"
        )
    conn = sqlite3.connect(_DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError("Requested data not found in the database.")
    return row[0]


# ---------------------------------------------------------------------------
# Public tools that an agent can call
# ---------------------------------------------------------------------------

def get_net_cash_from_operating(year: int) -> float:
    """Return UPS's net cash from operating activities (in millions) for the given year."""
    query = "SELECT net_cash_from_operating FROM operating_cash_flow WHERE year = ?;"
    value = _fetch_single_value(query, (year,))
    return float(value)


def compute_percentage_change(new_value: float, old_value: float) -> str:
    """Compute the percentage change from old_value to new_value, rounded to nearest whole %, as a string.

    Example:
        >>> compute_percentage_change(110, 100)
        '10%'
    """
    if old_value == 0:
        raise ValueError("Old value is zero, cannot compute percentage change.")
    change = (new_value - old_value) / old_value * 100
    return f"{round(change)}%"