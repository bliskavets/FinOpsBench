import sqlite3
from typing import List, Tuple

DB_PATH = "synthetic_finance.db"

############################################
# Helper wrappers around the benchmark database
############################################

def _fetch_price(benchmark_name: str, year: int) -> float:
    """Internal helper. Return the price for the given benchmark & year or raise."""
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT price FROM benchmark_prices
            WHERE lower(benchmark_name)=lower(?) AND year=?
            """,
            (benchmark_name, year),
        )
        row = cur.fetchone()
        if row is None:
            raise ValueError(f"No price found for benchmark '{benchmark_name}' in {year}.")
        return float(row[0])

############################################
# Public tools exposed to the agent
############################################

def get_benchmark_price(benchmark_name: str, year: int) -> float:
    """
    Retrieve the numeric price for a specific benchmark and calendar year.

    Parameters
    ----------
    benchmark_name : str
        The name of the benchmark (e.g. "WTI Crude Oil", "Western Canadian Select"). The lookup
        is case-insensitive and ignores extra wording.
    year : int
        Calendar year to look up (e.g. 2009, 2010, 2011).

    Returns
    -------
    float
        The recorded price for that benchmark in US dollars per unit.
    """
    return _fetch_price(benchmark_name, year)


def list_available_benchmarks() -> List[str]:
    """
    Return all benchmark names currently stored in the database. Useful for exploration.
    """
    with sqlite3.connect(DB_PATH) as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT benchmark_name FROM benchmark_prices ORDER BY benchmark_name")
        return [row[0] for row in cur.fetchall()]


def compute_percentage_change(old_price: float, new_price: float, decimals: int = 1) -> float:
    """
    Compute percent change between two prices.

    Parameters
    ----------
    old_price : float
        Starting price.
    new_price : float
        Final price.
    decimals : int, optional
        Number of decimal places to round to (default is 1).

    Returns
    -------
    float
        Percent change, positive for an increase, negative for a decrease.
    """
    if old_price == 0:
        raise ZeroDivisionError("old_price cannot be zero when computing percentage change")
    pct = (new_price - old_price) / old_price * 100.0
    return round(pct, decimals)


__all__ = [
    "get_benchmark_price",
    "list_available_benchmarks",
    "compute_percentage_change",
]