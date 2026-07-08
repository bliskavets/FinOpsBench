import sqlite3
from typing import Union

DB_PATH = "synthetic_finance.db"


def _query_db(query: str, params: tuple) -> Union[float, None]:
    """Internal helper for database access (single-value queries)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        cur = conn.cursor()
        cur.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def get_benchmark_price(benchmark: str, year: int) -> float:
    """
    Return the annual average price for a given benchmark and year.

    Parameters
    ----------
    benchmark : str
        Name of the benchmark (case-insensitive match).
    year : int
        Calendar year.

    Returns
    -------
    float
        Average price for that benchmark in that year.
    """
    price = _query_db(
        """
        SELECT average_price
        FROM benchmark_prices
        WHERE lower(benchmark) = lower(?) AND year = ?
        """,
        (benchmark, year),
    )
    if price is None:
        raise ValueError(f"Price for benchmark '{benchmark}' in {year} not found.")
    return price


def calculate_percentage_change(start_price: float, end_price: float) -> float:
    """
    Calculate the percentage change from start_price to end_price.

    Parameters
    ----------
    start_price : float
        Initial value.
    end_price : float
        Final value.

    Returns
    -------
    float
        Percentage change, positive for increase and negative for decrease.
    """
    if start_price == 0:
        raise ValueError("start_price cannot be zero when calculating percentage change.")
    return (end_price - start_price) / start_price * 100.0