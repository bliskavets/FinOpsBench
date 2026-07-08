import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _fetch_return(series_name: str, year: int) -> Union[float, None]:
    """Internal helper that fetches the cumulative return value for a given
    series and year from the synthetic database. Returns None if no row exists.
    The helper is *not* exposed as a tool – it is only used inside the
    user-facing tool functions defined below.
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT return_value
            FROM annual_returns
            WHERE series_name = ? AND year = ?
            """,
            (series_name.lower(), year),
        )
        row = cur.fetchone()
        return float(row[0]) if row else None
    finally:
        conn.close()


# --------------------------  Public tools  -------------------------- #

def get_return_for_series(series_name: str, year: int) -> float:
    """Return the cumulative total shareholder return (indexed to $100 in 2013)
    for the specified *series_name* in the specified *year*.

    Example usage:
        >>> get_return_for_series("apple inc .", 2014)
        149.0
    """
    result = _fetch_return(series_name.strip().lower(), year)
    if result is None:
        raise ValueError(
            f"No return figure found for series '{series_name}' in year {year}."
        )
    return result


def calculate_difference_between_series(
    first_series: str, second_series: str, year: int
) -> float:
    """Return the arithmetic difference between the cumulative returns of
    *first_series* and *second_series* for the given *year* (first – second).

    A positive value means *first_series* out-performed *second_series*; a
    negative value means the opposite.
    """
    first_val = get_return_for_series(first_series, year)
    second_val = get_return_for_series(second_series, year)
    return first_val - second_val