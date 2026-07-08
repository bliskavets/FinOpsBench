import sqlite3
from typing import Union, Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator

# ---------------------------------------------------------------------------
# Helper used internally by several tools (NOT exposed as a tool itself)
# ---------------------------------------------------------------------------

def _fetch_aro_balance_million(year: int) -> Optional[float]:
    """Internal helper that queries the database for the ARO balance (in millions) at 31-Dec of the given year.
    Returns the balance as a float or ``None`` if the year is not present in the table.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT balance_million FROM aro_balances WHERE year = ?;", (year,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None

# ---------------------------------------------------------------------------
#                     PUBLIC TOOLS AVAILABLE TO THE AGENT
# ---------------------------------------------------------------------------

def get_aro_balance_million(year: Union[int, str]) -> float:
    """Return the Asset Retirement Obligation balance for the specified year (31-Dec) **in millions of dollars**.

    Parameters
    ----------
    year : int | str
        Calendar year to look up (e.g. 2002).

    Returns
    -------
    float
        Balance expressed in *millions* of USD.

    Example
    -------
    >>> get_aro_balance_million(2002)
    15.0
    """
    yr_int = int(year)
    balance = _fetch_aro_balance_million(yr_int)
    if balance is None:
        raise ValueError(f"No ARO balance found for year {year}")
    return balance


def convert_millions_to_dollars(amount_in_millions: Union[int, float]) -> int:
    """Convert a monetary amount expressed in millions of dollars to **absolute dollars** (integer).

    Example
    -------
    >>> convert_millions_to_dollars(15)
    15000000
    """
    return int(float(amount_in_millions) * 1_000_000)


def subtract_values(value_later: Union[int, float], value_earlier: Union[int, float]) -> int:
    """Return the arithmetic difference ``value_later - value_earlier`` as an integer.

    This generic arithmetic tool can be reused for multiple kinds of numeric comparisons.
    """
    return int(value_later - value_earlier)
