import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"


def _query_single_amount(year: int, change_type: str) -> Optional[float]:
    """Internal helper to fetch a single numeric amount from the equity_changes table.

    Parameters
    ----------
    year : int
        Calendar year to filter on (e.g., 2012).
    change_type : str
        One of the labels stored in the *change_type* column, such as
        "dividends" or "share_repurchases".

    Returns
    -------
    Optional[float]
        The *amount* associated with the specified (year, change_type) pair.
        Returns ``None`` if no matching row exists.  Values are stored with
        the accounting sign from the financial statement (cash outflows are
        negative).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount
          FROM equity_changes
         WHERE year = ? AND change_type = ?
         LIMIT 1;
        """,
        (year, change_type),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_cash_dividends_amount(year: int) -> float:
    """Return cash dividends declared for *year* (negative value for outflow).

    Example
    -------
    >>> get_cash_dividends_amount(2012)
    -497.0
    """
    result = _query_single_amount(year, "dividends")
    if result is None:
        raise ValueError(f"No dividend data found for year {year}")
    return result


def get_common_stock_repurchases_amount(year: int) -> float:
    """Return cash used for common-stock repurchase programs for *year*.

    The returned number is negative, reflecting a cash outflow from the
    company to its shareholders.
    """
    result = _query_single_amount(year, "share_repurchases")
    if result is None:
        raise ValueError(f"No share-repurchase data found for year {year}")
    return result