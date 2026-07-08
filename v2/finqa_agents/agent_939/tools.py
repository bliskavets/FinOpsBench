import sqlite3
from typing import Optional

_DB_PATH = "synthetic_finance.db"  # default location created by the generator

###########################################################################
# Helper utilities (not exposed as tools, just internal helpers)
###########################################################################

def _fetch_metric_amount(metric: str, year: int, db_path: str = _DB_PATH) -> Optional[float]:
    """Internal helper that queries the DB and returns the amount for the
    given metric & year or ``None`` if the row does not exist."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT amount FROM financial_metrics
            WHERE metric = ? AND year = ?
            """,
            (metric, year),
        )
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()

###########################################################################
# TOOLS – these functions will be made available to the agent
###########################################################################

def get_pre_tax_earnings(year: int) -> float:  # type: ignore
    """Return the company pre-tax earnings (in millions) for the specified
    calendar year.

    Example::
        >>> get_pre_tax_earnings(2011)
        4443.0
    """
    value = _fetch_metric_amount("pre_tax_earnings", year)
    if value is None:
        raise ValueError(f"Pre-tax earnings for year {year} not found in database.")
    return value


def compute_growth_rate(previous_year_value: float, current_year_value: float) -> float:  # type: ignore
    """Compute the percentage growth rate from *previous_year_value* to
    *current_year_value*.

    The formula used is::

        (current - previous) / previous * 100

    A negative result represents a decline.  The raw float percentage is
    returned (e.g. -34.7 for a 34.7 % decrease).
    """
    if previous_year_value == 0:
        raise ZeroDivisionError("Previous year value is zero – growth rate undefined.")
    return (current_year_value - previous_year_value) / previous_year_value * 100


def format_percentage(value: float, decimals: int = 1) -> str:  # type: ignore
    """Format *value* as a percentage string with the given number of *decimals*.

    Example::
        >>> format_percentage(-34.6789)
        '-34.7%'
    """
    formatted = f"{round(value, decimals):.{decimals}f}%"
    return formatted

###########################################################################
# __all__ controls what gets imported when using `from tools import *`
###########################################################################

__all__ = [
    "get_pre_tax_earnings",
    "compute_growth_rate",
    "format_percentage",
]