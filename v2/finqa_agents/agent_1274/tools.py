import sqlite3
from typing import Union, Optional

DB_PATH = "synthetic_finance.db"  # All tools will assume the DB lives here.

# ---------------------------------------------------------------------------
# Low-level helper (kept private – not exposed as a tool)
# ---------------------------------------------------------------------------

def _fetch_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that runs a SELECT statement expected to return a
    single numeric cell.  If the query yields no result, ``None`` is returned.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    return None if row is None else row[0]

# ---------------------------------------------------------------------------
# TOOL 1
# ---------------------------------------------------------------------------

def get_net_cash_from_operations(year: int) -> Union[float, None]:
    """
    Retrieve the GAAP measure "net cash provided by operating activities" for
    a given fiscal year.

    Parameters
    ----------
    year : int
        The fiscal year for which the amount is requested (e.g., 2013).

    Returns
    -------
    float or None
        The amount in millions of U.S. dollars, or ``None`` if the year is
        not present in the database.
    """
    query = "SELECT net_cash_from_operations FROM financials WHERE year = ?"
    return _fetch_single_value(query, (year,))

# ---------------------------------------------------------------------------
# TOOL 2
# ---------------------------------------------------------------------------

def get_cash_flow_non_gaap(year: int) -> Union[float, None]:
    """
    Retrieve the company-defined non-GAAP cash-flow metric for the specified
    fiscal year.

    According to the scenario, this figure is equal to:
        Net cash provided by operating activities – Additions to properties

    (The subtraction has already been performed in the stored data.)

    Parameters
    ----------
    year : int
        The fiscal year of interest.

    Returns
    -------
    float or None
        The cash-flow value in millions of U.S. dollars, or ``None`` when the
        year does not exist in the database.
    """
    query = "SELECT cash_flow FROM financials WHERE year = ?"
    return _fetch_single_value(query, (year,))

# ---------------------------------------------------------------------------
# TOOL 3
# ---------------------------------------------------------------------------

def calculate_percentage(part: float, whole: float, precision: int = 2) -> str:
    """
    Calculate the percentage that *part* represents of *whole* and return it
    as a formatted string.

    For example, ``calculate_percentage(1170, 1807)`` returns ``"64.75%"``.

    Parameters
    ----------
    part : float
        The numerator of the fraction.
    whole : float
        The denominator of the fraction.
    precision : int, optional (default=2)
        Number of decimal places to include in the formatted percentage.

    Returns
    -------
    str
        The formatted percentage (e.g., "64.75%"), or "N/A" if *whole* is
        zero or ``None``.
    """
    if whole in (0, None):
        return "N/A"
    percentage = (part / whole) * 100
    return f"{percentage:.{precision}f}%"