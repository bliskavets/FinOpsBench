import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # The database is created by synthetic_db_generator.py


def _fetch_metric(year: int, metric: str, db_path: str = _DB_PATH) -> Optional[float]:
    """Internal helper to fetch a numeric metric for a given year.

    Returns
    -------
    Optional[float]
        The numeric value if found, otherwise ``None``.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT value
        FROM income_statement
        WHERE year = ? AND metric = ?
        LIMIT 1
        """,
        (year, metric),
    )
    row = cur.fetchone()
    conn.close()
    return None if row is None else float(row[0])


# ---------------------------------------------------------------------------
# Public tools that an agent can use.  Each function contains a comprehensive
# docstring so that the agent can understand the purpose of the tool without
# needing to inspect its implementation.
# ---------------------------------------------------------------------------

def get_net_sales(year: int) -> float:
    """Retrieve *net sales* for a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year (e.g., 2003 or 2004).

    Returns
    -------
    float
        Net sales expressed in millions.

    Example
    -------
    >>> get_net_sales(2004)
    1890.1
    """
    value = _fetch_metric(year, "net sales")
    if value is None:
        raise ValueError(f"Net sales for year {year} not found in the database.")
    return value


def calculate_percentage_change(base_value: float, new_value: float) -> float:
    """Calculate the percentage change from *base_value* to *new_value*.

    The formula applied is::

        ((new_value - base_value) / base_value) * 100

    Parameters
    ----------
    base_value : float
        The starting value (denominator).
    new_value : float
        The ending value (numerator component).

    Returns
    -------
    float
        The percentage change, **not** rounded, expressed as a positive or
        negative decimal (e.g., ``9.123`` for 9.123%).
    """
    if base_value == 0:
        raise ZeroDivisionError("base_value cannot be zero when computing percentage change.")
    return ((new_value - base_value) / base_value) * 100


def pretty_format_percentage(value: float, decimals: int = 0) -> str:
    """Format a numeric percentage into a human-readable string.

    Parameters
    ----------
    value : float
        The raw percentage value, e.g., ``9.123``.
    decimals : int, default 0
        Number of decimal places to keep when rounding.

    Returns
    -------
    str
        A string with a trailing percent sign. For instance ``"9%"``.
    """
    rounded = round(value, decimals)
    # Convert -0.0 to 0.0 for aesthetics
    if rounded == -0.0:
        rounded = 0.0
    # Strip any insignificant trailing zeros if decimals > 0
    if decimals > 0:
        formatted_num = (f"{rounded:.{decimals}f}").rstrip("0").rstrip(".")
    else:
        formatted_num = str(int(rounded))
    return f"{formatted_num}%"