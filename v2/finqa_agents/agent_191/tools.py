import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Helper to open a read-only connection to the SQLite database."""
    # URI mode with immutable=1 opens read-only which is slightly safer.
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


# ---------------------------------------------------------------------------
# Tool 1
# ---------------------------------------------------------------------------

def get_capital_ratio_value(ratio_name: str, year: int) -> Optional[float]:
    """
    Retrieve a numeric value for a specific capital-structure ratio and year.

    Parameters
    ----------
    ratio_name : str
        Name of the ratio (for example: "debt_to_capital").
    year : int
        Calendar year of interest (e.g., 2013).

    Returns
    -------
    float or None
        The stored ratio value, or None if the pair (ratio_name, year) does not
        exist in the database.
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ratio_value
            FROM capital_ratios
            WHERE ratio_name = ? AND year = ?
            """,
            (ratio_name, year),
        )
        row = cur.fetchone()
        return row[0] if row else None


# ---------------------------------------------------------------------------
# Tool 2
# ---------------------------------------------------------------------------

def compute_percent_change(new_value: float, old_value: float, absolute: bool = True) -> float:
    """
    Compute the percentage change from `old_value` to `new_value`.

    If `absolute` is True (default), the absolute magnitude of the change is
    returned so that an increase or decrease is reported as a positive number.

    Examples
    --------
    >>> compute_percent_change(57.9, 58.7)
    1.358…
    """
    if old_value == 0:
        raise ZeroDivisionError("old_value must be non-zero to compute percent change.")

    delta = new_value - old_value
    pct_change = delta / old_value * 100.0
    return abs(pct_change) if absolute else pct_change


# ---------------------------------------------------------------------------
# Tool 3
# ---------------------------------------------------------------------------

def format_percentage(value: float, precision: int = 2) -> str:
    """
    Format a numeric percentage to a string with a trailing percent sign.

    Parameters
    ----------
    value : float
        Numeric value to format (e.g., 1.357).
    precision : int, default 2
        Number of decimal places.

    Returns
    -------
    str
        Formatted string such as "1.36%".
    """
    format_str = "{:." + str(precision) + "f}%"
    return format_str.format(value)
