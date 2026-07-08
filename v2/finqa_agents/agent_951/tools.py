import sqlite3
from typing import Optional

DB_PATH = "synthetic_finance.db"  # default location created by synthetic_db_generator.py


def _fetch_amount(year: int, date_label: str, category: str, db_path: Optional[str] = None) -> float:
    """Low-level helper that fetches the numeric amount (in millions) from the
    database for the requested (year, date_label, category) triple.

    Parameters
    ----------
    year : int
        Calendar year (e.g., 2011)
    date_label : str
        Snapshot label (e.g., "december 31", "january 1") – comparison is
        case-insensitive in the query.
    category : str
        One of the liability categories such as "residential mortgages",
        "home equity", or "total" – comparison is also case-insensitive.
    db_path : Optional[str]
        Override to point to a different SQLite file.  Defaults to
        ``synthetic_finance.db``.

    Returns
    -------
    float
        Amount expressed in millions of dollars.

    Raises
    ------
    ValueError
        If no matching row is found in the database.
    """
    path = db_path or DB_PATH
    conn = sqlite3.connect(path)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT amount_millions
          FROM liability_details
         WHERE year = ?
           AND lower(date_label) = lower(?)
           AND lower(category) = lower(?)
        """,
        (year, date_label, category),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        raise ValueError(
            f"Amount not found for year={year}, date_label='{date_label}', category='{category}'"
        )
    return float(row[0])


# ----------------------------- PUBLIC TOOLS ----------------------------- #

def get_liability_amount(year: int, date_label: str, category: str) -> float:
    """Return the liability amount (in millions) for the specified category.

    Example
    -------
    >>> get_liability_amount(2011, "december 31", "residential mortgages")
    83.0
    """
    return _fetch_amount(year, date_label, category)


def calculate_percentage(numerator: float, denominator: float, round_to_int: bool = True) -> str:
    """Calculate *numerator / denominator* as a percentage.

    By default, the result is rounded to the nearest integer and returned as a
    string with a trailing "%" (e.g., "64%"), which matches the format expected
    in the answer for this dataset.
    """
    if denominator == 0:
        raise ZeroDivisionError("Denominator for percentage calculation is zero.")
    perc = numerator / denominator * 100.0
    if round_to_int:
        perc = round(perc)
    if perc.is_integer():
        return f"{int(perc)}%"
    return f"{perc}%"