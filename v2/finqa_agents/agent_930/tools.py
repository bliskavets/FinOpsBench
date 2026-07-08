import sqlite3
from typing import List, Union

DB_PATH = "synthetic_finance.db"


def _get_connection():
    """Internal helper to obtain a read-only SQLite connection to the finance DB."""
    # URI mode with immutable=1 makes the database effectively read-only
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro&immutable=1", uri=True)


def list_available_years() -> List[int]:
    """
    Return a list of all fiscal years for which capital-expenditure data is stored.

    Example usage:
        >>> list_available_years()
        [2011, 2012, 2013]
    """
    with _get_connection() as conn:
        cur = conn.execute("SELECT year FROM capital_expenditures ORDER BY year ASC;")
        return [row[0] for row in cur.fetchall()]


def fetch_capital_expenditure(year: Union[int, str]) -> float:
    """
    Retrieve the capital expenditure amount (in millions) for a given fiscal year.

    Parameters
    ----------
    year : int | str
        The fiscal year whose capital-expenditure value is requested.

    Returns
    -------
    float
        The capital expenditure for the specified year, expressed in millions.

    Raises
    ------
    ValueError
        If the year is not present in the database.
    """
    try:
        year_int = int(year)
    except (TypeError, ValueError):
        raise ValueError("Year must be convertible to an integer.") from None

    with _get_connection() as conn:
        cur = conn.execute(
            "SELECT amount_million FROM capital_expenditures WHERE year = ?;",
            (year_int,),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No capital-expenditure data found for year {year_int}.")
        return float(row[0])