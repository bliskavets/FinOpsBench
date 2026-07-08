import sqlite3
from typing import Optional

# Path to the SQLite DB that ``synthetic_db_generator.py`` creates.
DB_PATH = "synthetic_finance.db"


def _fetch_cumulative_return(date: str, entity: str) -> Optional[float]:
    """Internal helper that fetches a cumulative_return from the DB.

    Parameters
    ----------
    date : str
        Date string exactly as stored in DB, e.g. "december 31 2017".
    entity : str
        Entity name, e.g. "PMI" or "S&P 500".

    Returns
    -------
    Optional[float]
        The cumulative return value or ``None`` if not found.
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_return
        FROM performance_returns
        WHERE date = ? AND entity = ?
        """,
        (date, entity),
    )
    row = cur.fetchone()
    conn.close()
    return row[0] if row else None


# -------------------------- PUBLIC TOOLS -------------------------- #

def get_cumulative_return_for_pmi(date: str) -> float:
    """Return PMI's cumulative total shareholder return for the specified date.

    Example usage:
    >>> get_cumulative_return_for_pmi("december 31 2017")
    156.8
    """
    result = _fetch_cumulative_return(date, "PMI")
    if result is None:
        raise ValueError(f"No PMI data for date '{date}' in the database.")
    return result


def get_cumulative_return_for_sp500(date: str) -> float:
    """Return S&P 500 index cumulative total shareholder return for the specified date.

    Example usage:
    >>> get_cumulative_return_for_sp500("december 31 2017")
    208.1
    """
    result = _fetch_cumulative_return(date, "S&P 500")
    if result is None:
        raise ValueError(f"No S&P 500 data for date '{date}' in the database.")
    return result


def list_available_dates() -> list:
    """Return a list of all dates for which performance data exists in the DB."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT DISTINCT date FROM performance_returns ORDER BY date")
    dates = [row[0] for row in cur.fetchall()]
    conn.close()
    return dates
