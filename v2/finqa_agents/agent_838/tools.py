import sqlite3
from pathlib import Path

DB_PATH = Path("synthetic_finance.db")


def _get_connection(db_path: Path = DB_PATH):
    """Internal helper to get a SQLite connection."""
    return sqlite3.connect(db_path)


# -------------------- TOOLS AVAILABLE TO THE AGENT -------------------- #

def list_available_dates_for_ticker(ticker: str):
    """Return a sorted list of all dates that have cumulative return records for the given ticker symbol.

    Parameters
    ----------
    ticker : str
        The ticker symbol (e.g. "CITI", "SP500").

    Returns
    -------
    list[str]
        List with date strings in ascending order (ISO-like strings such as '31-dec-2010').
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT DISTINCT date
            FROM cumulative_returns
            WHERE ticker = ?
            ORDER BY date
            """,
            (ticker.upper(),),
        )
        rows = cur.fetchall()
    return [row[0] for row in rows]


def get_cumulative_return_on_date(ticker: str, date: str):
    """Fetch the cumulative total return value for the given `ticker` on a specific `date`.

    Parameters
    ----------
    ticker : str
        The ticker symbol (e.g. "CITI").
    date : str
        Date string exactly as stored in the database (e.g. '31-dec-2015').

    Returns
    -------
    float
        The cumulative total return (base = 100 on 31-Dec-2010).
    """
    with _get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT return_value
            FROM cumulative_returns
            WHERE ticker = ? AND date = ?
            LIMIT 1
            """,
            (ticker.upper(), date),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No data for ticker '{ticker}' on date '{date}'.")
    return float(row[0])


def calculate_percentage_growth(start_value: float, end_value: float, precision: int = 2):
    """Compute percentage growth from `start_value` to `end_value`.

    The result is (end - start) / start * 100.

    Parameters
    ----------
    start_value : float
        The initial value.
    end_value : float
        The final value.
    precision : int, optional
        Number of decimal places to round the percentage to.

    Returns
    -------
    str
        Growth percentage as a formatted string with a trailing % sign, e.g. '10.14%'.
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero to compute growth.")
    growth = (end_value - start_value) / start_value * 100
    return f"{growth:.{precision}f}%"