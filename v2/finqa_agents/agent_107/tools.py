import sqlite3
from typing import List, Union

_DB_PATH = "synthetic_finance.db"  # default path that will be created by the db generator


############################
# Low-level DB interaction #
############################

def _query_single_value(query: str, params: tuple) -> Union[float, None]:
    """Internal helper to fetch a single value from the synthetic database."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        row = cur.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def _query_many(query: str, params: tuple = ()) -> List[tuple]:
    """Internal helper to fetch many rows (read-only)."""
    conn = sqlite3.connect(_DB_PATH)
    try:
        cur = conn.execute(query, params)
        return cur.fetchall()
    finally:
        conn.close()

#####################
# Public tool APIs #
#####################

def get_available_years() -> List[int]:
    """Return a sorted list of years for which derivative notional data exists."""
    rows = _query_many("SELECT DISTINCT year FROM derivative_notional ORDER BY year;")
    return [r[0] for r in rows]


def get_notional_amount(year: int, instrument_type: str) -> float:
    """Return the notional amount (in millions) for a given derivative instrument and year.

    Parameters
    ----------
    year : int
        Fiscal year (e.g. 2012).
    instrument_type : str
        One of: "foreign_currency_hedge", "interest_rate_swap".
    """
    value = _query_single_value(
        "SELECT notional_million FROM derivative_notional WHERE year = ? AND instrument_type = ?;",
        (year, instrument_type),
    )
    if value is None:
        raise ValueError(f"No notional found for year={year}, instrument_type={instrument_type}")
    return float(value)


def calculate_ratio(numerator: float, denominator: float) -> float:
    """Return the ratio of two numeric values rounded to 2 decimal places.

    This helper abstracts the arithmetic so that an agent needs to perform an
    additional step after fetching the underlying numbers.
    """
    if denominator == 0:
        raise ValueError("Denominator is zero, cannot divide.")
    return round(numerator / denominator, 2)
