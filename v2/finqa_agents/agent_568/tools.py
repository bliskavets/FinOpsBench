import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH_DEFAULT = Path("synthetic_finance.db")

# ---------------------------------------------------------------------------
# Internal helper (not exposed as a tool)
# ---------------------------------------------------------------------------

def _get_connection(db_path: Optional[Path] = None):
    """Return a connection to the SQLite database.

    Parameters
    ----------
    db_path : Path, optional
        Path to the SQLite database. If None, the default path
        (synthetic_finance.db in the current working directory) is used.
    """
    if db_path is None:
        db_path = DB_PATH_DEFAULT
    return sqlite3.connect(db_path)

# ---------------------------------------------------------------------------
# Exposed tools
# ---------------------------------------------------------------------------

def get_stock_cumulative_value(stock_symbol: str, price_date: str, db_path: Optional[str] = None) -> float:  # noqa: D401,E501
    """Retrieve the cumulative value (base 100) for a specific stock and date.

    The function looks up the *cumulative total shareholder return index* value
    that the company discloses in its performance graph.  The data were
    pre-loaded into the synthetic_finance.db database by the generator script.

    Parameters
    ----------
    stock_symbol : str
        Ticker-like identifier (e.g., "DISCB", "S&P 500").  Case-insensitive.
    price_date : str
        ISO-formatted date string ``YYYY-MM-DD``.
    db_path : str, optional
        Custom path to the SQLite database.  If omitted, the default path (the
        database produced by *synthetic_db_generator.py*) is used.

    Returns
    -------
    float
        Cumulative value (where 100.00 corresponds to the initial investment).

    Raises
    ------
    ValueError
        If the combination of symbol and date is not found.
    """
    conn = _get_connection(Path(db_path) if db_path else None)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT cumulative_value
          FROM stock_performance
         WHERE lower(stock_symbol) = lower(?)
           AND price_date = ?
        """,
        (stock_symbol, price_date),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"No cumulative value found for symbol '{stock_symbol}' on '{price_date}'."
        )
    return float(row[0])


def calculate_percentage_return(start_value: float, end_value: float) -> float:
    """Calculate percentage change between *start_value* and *end_value*.

    The formula used is ``(end - start) / start * 100`` and the result is
    rounded to two decimals.

    Parameters
    ----------
    start_value : float
        Beginning cumulative value.
    end_value : float
        Ending cumulative value.

    Returns
    -------
    float
        Percentage change rounded to two decimals (positive or negative).
    """
    if start_value == 0:
        raise ZeroDivisionError("start_value must be non-zero when computing percentage return")
    pct = (end_value - start_value) / start_value * 100
    return round(pct, 2)
