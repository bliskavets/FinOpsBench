import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"

########################
# Database helper
########################

def _query_single_value(query: str, params: tuple) -> Optional[float]:
    """Internal helper that executes *one* SELECT statement and returns the first column of
    the first row.  If nothing is found, returns ``None``.  The helper opens the
    database in read-only mode to avoid accidental writes from within the tool
    layer.
    """
    # URI mode with immutable flag guarantees the file is opened read-only.
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()

########################
# Public tools
########################

def fetch_beginning_aro_balance(year: int) -> float:
    """Return the *beginning* Asset Retirement Obligation balance (in millions USD)
    reported for the given calendar ``year``.

    Parameters
    ----------
    year : int
        The fiscal year **whose opening balance you wish to retrieve**.  For
        example, *year=2007* will deliver the ARO amount that existed on
        1-Jan-2007 (which equals the ending balance of 2006).
    """
    value = _query_single_value(
        "SELECT beginning_balance_mil FROM aro_balances WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No ARO opening balance found for year {year}.")
    return value


def fetch_ending_aro_balance(year: int) -> float:
    """Return the *ending* Asset Retirement Obligation balance (in millions USD)
    for the specified fiscal ``year`` (i.e. the balance as of 31-Dec-{year})."""
    value = _query_single_value(
        "SELECT ending_balance_mil FROM aro_balances WHERE year = ?;", (year,)
    )
    if value is None:
        raise ValueError(f"No ARO ending balance found for year {year}.")
    return value


def compute_percentage_change(old_value: float, new_value: float) -> float:
    """Compute the percentage change from ``old_value`` to ``new_value``.

    The result is expressed as a *positive* percentage if ``new_value`` is
    greater than ``old_value`` and negative otherwise.
    """
    if old_value == 0:
        raise ZeroDivisionError("Cannot compute percentage change from a zero baseline.")
    return (new_value - old_value) / old_value * 100.0