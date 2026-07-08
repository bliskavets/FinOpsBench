import sqlite3
from pathlib import Path

_DB_PATH_DEFAULT = Path(__file__).parent / "synthetic_finance.db"


def _get_connection(db_path: Path = _DB_PATH_DEFAULT):
    """Internal helper to open a read-only SQLite connection."""
    return sqlite3.connect(str(db_path))


def get_liability_balance(year: int) -> float:
    """
    Return the total indemnification and repurchase liability balance (in
    millions of dollars) recorded at year-end for the specified *year*.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2011).

    Returns
    -------
    float
        Liability balance in millions of dollars.
    """
    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT liability_million FROM liabilities_yearly WHERE year = ?;",
            (year,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No liability data found for year {year}")
        return float(row[0])


def format_percentage(part: float, whole: float) -> str:
    """
    Helper tool that formats *part* as a percentage of *whole* rounded to one
    decimal place and appends the percent sign.

    Example
    -------
    >>> format_percentage(130.0, 294.0)
    '44.2%'
    """
    if whole == 0:
        raise ZeroDivisionError("'whole' value must not be zero when computing percentage")
    pct = round((part / whole) * 100, 1)
    return f"{pct}%"