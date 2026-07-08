import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _query_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to fetch a single value from the sqlite database"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(query, params)
    row = cur.fetchone()
    conn.close()
    if row is None:
        return None
    return row[0]


def get_cumulative_return(entity_name: str, year: int) -> float:
    """
    Return the cumulative total shareholder return value for the given entity and year.

    Parameters
    ----------
    entity_name : str
        Name of the entity (e.g., "state street corporation", "s&p 500 index").  Case-insensitive.
    year : int
        Calendar year for which to retrieve the cumulative return.

    Returns
    -------
    float
        Numeric cumulative return value stored in the database.
    """
    query = (
        "SELECT cumulative_return FROM shareholder_returns "
        "WHERE LOWER(entity)=LOWER(?) AND year=? LIMIT 1;"
    )
    value = _query_single_value(query, (entity_name, year))
    if value is None:
        raise ValueError(f"No cumulative return found for entity '{entity_name}' in year {year}.")
    return value


def compute_percentage_ratio(part_value: float, base_value: float) -> str:
    """
    Compute the percentage ratio (part_value / base_value * 100) rounded to the
    nearest whole number and return it as a string with a percent sign.

    Example
    -------
    >>> compute_percentage_ratio(61, 109)
    '56%'
    """
    if base_value == 0:
        raise ZeroDivisionError("Base value for percentage computation cannot be zero.")
    percentage = (part_value / base_value) * 100
    rounded = int(round(percentage))
    return f"{rounded}%"